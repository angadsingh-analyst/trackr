"""Tag identity, assignment, activity, filters, CSV, and demo invariants."""

from datetime import datetime
import csv
import io

from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from trackr.activity import to_activity_row
from trackr.analytics import (
    critical_unresolved,
    status_summary,
    unresolved_issue_rows,
    unresolved_priority_counts,
)
from trackr.constants import (
    ACTIVITY_TAG_ADDED,
    ACTIVITY_TAG_REMOVED,
    MAX_TAGS_PER_ISSUE,
    SCOPE_ARCHIVED,
    TAG_MAX_LENGTH,
)
from trackr.demo_data import DEMO_ISSUE_TAGS, DEMO_TAGS
from trackr.issue_csv import CSV_COLUMNS, issues_csv
from trackr.issues_filters import (
    DEFAULT_FILTERS,
    PARAM_ORDER,
    VIEW_BOARD,
    IssueFilters,
    cleared_issue_filters,
    filters_from_saved_view,
    issue_filters_query,
    issues_path,
    parse_issue_params,
    parse_issue_query,
    saved_view_name,
)
from trackr.models import Issue, IssueActivity, IssueTag, Tag
from trackr.queries.issues import filtered_issue_statement
from trackr.queries.tags import list_tags, tags_by_issue_ids
from trackr.services.issues import (
    archive_issue,
    create_issue,
    delete_issue,
    restore_issue,
    update_issue,
)
from trackr.services.tags import create_or_get_tag, set_issue_tags, validate_tag_name

CLOCK = datetime(2026, 8, 1, 10, 0, 0)
LATER = datetime(2026, 8, 2, 11, 0, 0)
VALID = {
    "title": "Service issue",
    "description": "Body",
    "status": "Open",
    "priority": "High",
    "category": "Backend",
    "assignee": "Priya Shah",
}


def _stamp(_value):
    return "1 Aug 2026, 10:00 AM"


def _ids(session, filters: IssueFilters) -> list[int]:
    rows = list(session.exec(filtered_issue_statement(*filters.as_tuple())).all())
    return [row.id for row in rows]


def _form_for(issue: Issue) -> dict:
    return {
        "title": issue.title,
        "description": issue.description,
        "status": issue.status,
        "priority": issue.priority,
        "category": issue.category,
        "assignee": issue.assignee or "",
    }


def test_normalize_whitespace_and_casing():
    for raw in (" Regression ", "REGRESSION", "regression", "  Regression   "):
        error, display, normalized = validate_tag_name(raw)
        assert error is None
        assert display == " ".join(raw.split())
        assert normalized == "regression"


def test_normalize_repeated_internal_whitespace():
    error, display, normalized = validate_tag_name("  Tech    Debt  ")
    assert error is None
    assert display == "Tech Debt"
    assert normalized == "tech debt"


def test_normalize_unicode_casefold_expansion():
    error, display, normalized = validate_tag_name("İ")
    assert error is None
    assert display == "İ"
    assert normalized == "İ".casefold()
    assert len(normalized) >= len(display)


def test_normalize_rejects_empty_and_controls_and_length():
    assert validate_tag_name("")[0]
    assert validate_tag_name("   ")[0]
    assert validate_tag_name(None)[0]
    assert validate_tag_name("\x00bug")[0]
    assert validate_tag_name("bad\ntag")[0]
    assert validate_tag_name("a" * (TAG_MAX_LENGTH + 1))[0]
    error, display, normalized = validate_tag_name("a" * TAG_MAX_LENGTH)
    assert error is None
    assert display == "a" * TAG_MAX_LENGTH
    assert normalized == "a" * TAG_MAX_LENGTH


def test_normalize_allows_hyphen_and_unicode():
    error, display, normalized = validate_tag_name("front-end café")
    assert error is None
    assert display == "front-end café"
    assert normalized == "front-end café".casefold()


def test_create_or_get_tag_new_and_existing(session):
    created = create_or_get_tag(session, " Regression ")
    session.commit()
    assert created.status == "created"
    assert created.tag is not None
    assert created.tag.name == "Regression"
    assert created.tag.normalized_name == "regression"

    duplicate = create_or_get_tag(session, "REGRESSION")
    session.commit()
    assert duplicate.status == "existing"
    assert duplicate.tag is not None
    assert duplicate.tag.id == created.tag.id
    assert duplicate.tag.name == "Regression"
    assert [tag.id for tag in session.exec(select(Tag)).all()] == [created.tag.id]


def test_create_or_get_tag_invalid(session):
    result = create_or_get_tag(session, "   ")
    assert result.status == "invalid"
    assert session.exec(select(Tag)).first() is None


def test_set_tags_none_to_one_and_activity(session):
    issue = create_issue(session, VALID, now=CLOCK).issue
    tag = create_or_get_tag(session, "Regression").tag
    session.commit()
    result = set_issue_tags(session, issue.id, [tag.id], now=LATER)
    session.commit()
    session.refresh(issue)
    assert result.status == "updated"
    assert issue.updated_at == LATER
    assert issue.status == "Open"
    assert issue.resolved_at is None
    assert issue.archived_at is None
    links = list(session.exec(select(IssueTag)).all())
    assert [(link.issue_id, link.tag_id) for link in links] == [(issue.id, tag.id)]
    added = [
        row
        for row in session.exec(select(IssueActivity)).all()
        if row.event_type == ACTIVITY_TAG_ADDED
    ]
    assert len(added) == 1
    assert added[0].new_value == "Regression"
    assert added[0].old_value is None


def test_set_tags_one_to_many_remove_replace_unchanged(session):
    issue = create_issue(session, VALID, now=CLOCK).issue
    alpha = create_or_get_tag(session, "Accessibility").tag
    regression = create_or_get_tag(session, "Regression").tag
    tech = create_or_get_tag(session, "Tech Debt").tag
    session.commit()
    set_issue_tags(session, issue.id, [regression.id], now=CLOCK)
    session.commit()

    many = set_issue_tags(
        session, issue.id, [tech.id, alpha.id, regression.id], now=LATER
    )
    session.commit()
    assert many.status == "updated"
    names = [
        tag.name
        for tag in tags_by_issue_ids(session, [issue.id])[issue.id]
    ]
    assert names == ["Accessibility", "Regression", "Tech Debt"]
    added = [
        row.new_value
        for row in session.exec(select(IssueActivity)).all()
        if row.event_type == ACTIVITY_TAG_ADDED and row.created_at == LATER
    ]
    assert added == ["Accessibility", "Tech Debt"]

    removed = set_issue_tags(
        session, issue.id, [alpha.id], now=datetime(2026, 8, 3, 9, 0, 0)
    )
    session.commit()
    assert removed.status == "updated"
    assert [
        tag.name for tag in tags_by_issue_ids(session, [issue.id])[issue.id]
    ] == ["Accessibility"]

    replaced = set_issue_tags(
        session, issue.id, [tech.id], now=datetime(2026, 8, 3, 10, 0, 0)
    )
    session.commit()
    assert replaced.status == "updated"
    assert [
        tag.name for tag in tags_by_issue_ids(session, [issue.id])[issue.id]
    ] == ["Tech Debt"]

    session.refresh(issue)
    before = issue.updated_at
    activity_before = len(list(session.exec(select(IssueActivity)).all()))
    unchanged = set_issue_tags(
        session, issue.id, [tech.id], now=datetime(2026, 8, 4, 8, 0, 0)
    )
    session.commit()
    session.refresh(issue)
    assert unchanged.status == "unchanged"
    assert issue.updated_at == before
    assert len(list(session.exec(select(IssueActivity)).all())) == activity_before


def test_set_tags_unknown_duplicate_over_max_missing_archived(session):
    issue = create_issue(session, VALID, now=CLOCK).issue
    tags = [
        create_or_get_tag(session, name).tag
        for name in ("A", "B", "C", "D", "E", "F")
    ]
    session.commit()
    unknown = set_issue_tags(session, issue.id, [tags[0].id, 999])
    assert unknown.status == "invalid"
    assert session.exec(select(IssueTag)).first() is None

    duplicates = set_issue_tags(
        session, issue.id, [tags[0].id, tags[0].id, tags[1].id], now=LATER
    )
    session.commit()
    assert duplicates.status == "updated"
    assert len(list(session.exec(select(IssueTag)).all())) == 2

    too_many = set_issue_tags(session, issue.id, [tag.id for tag in tags])
    assert too_many.status == "invalid"
    assert too_many.error is not None
    assert str(MAX_TAGS_PER_ISSUE) in too_many.error
    assert len(list(session.exec(select(IssueTag)).all())) == 2

    missing = set_issue_tags(session, 404, [tags[0].id])
    assert missing.status == "missing"

    archive_issue(session, issue.id, now=datetime(2026, 8, 5, 9, 0, 0))
    session.commit()
    archived = set_issue_tags(session, issue.id, [tags[2].id])
    assert archived.status == "invalid_state"
    assert len(list(session.exec(select(IssueTag)).all())) == 2


def test_set_tags_deterministic_activity_order(session):
    issue = create_issue(session, VALID, now=CLOCK).issue
    zebra = create_or_get_tag(session, "Zebra").tag
    alpha = create_or_get_tag(session, "alpha").tag
    mid = create_or_get_tag(session, "Mid").tag
    session.commit()
    set_issue_tags(session, issue.id, [zebra.id], now=CLOCK)
    session.commit()
    set_issue_tags(session, issue.id, [alpha.id, mid.id], now=LATER)
    session.commit()
    added = [
        row.new_value
        for row in session.exec(select(IssueActivity)).all()
        if row.event_type == ACTIVITY_TAG_ADDED and row.created_at == LATER
    ]
    removed = [
        row.old_value
        for row in session.exec(select(IssueActivity)).all()
        if row.event_type == ACTIVITY_TAG_REMOVED and row.created_at == LATER
    ]
    assert added == ["alpha", "Mid"]
    assert removed == ["Zebra"]


def test_create_issue_tags_same_transaction_and_invalid_leaves_none(session):
    tag = create_or_get_tag(session, "API").tag
    session.commit()
    created = create_issue(session, VALID, now=CLOCK, tag_ids=[tag.id])
    session.commit()
    assert created.status == "created"
    assert created.issue is not None
    assert [
        item.name
        for item in tags_by_issue_ids(session, [created.issue.id])[created.issue.id]
    ] == ["API"]
    added = [
        row
        for row in session.exec(select(IssueActivity)).all()
        if row.event_type == ACTIVITY_TAG_ADDED
    ]
    assert len(added) == 1
    assert added[0].created_at == CLOCK

    invalid = create_issue(session, {**VALID, "title": "Broken tags"}, tag_ids=[999])
    assert invalid.status == "invalid"
    session.rollback()
    titles = [row.title for row in session.exec(select(Issue)).all()]
    assert "Broken tags" not in titles


def test_tags_only_save_updates_timestamp_not_status(session):
    created = create_issue(session, VALID, now=CLOCK)
    session.commit()
    issue = created.issue
    tag = create_or_get_tag(session, "Mobile").tag
    session.commit()
    field_result = update_issue(session, issue.id, _form_for(issue), now=LATER)
    tag_result = set_issue_tags(session, issue.id, [tag.id], now=LATER)
    session.commit()
    session.refresh(issue)
    assert field_result.status == "unchanged"
    assert tag_result.status == "updated"
    assert issue.updated_at == LATER
    assert issue.status == "Open"
    assert issue.resolved_at is None
    assert issue.archived_at is None


def test_archive_restore_preserve_links_without_tag_activity(session):
    created = create_issue(session, VALID, now=CLOCK)
    tag = create_or_get_tag(session, "Regression").tag
    session.commit()
    set_issue_tags(session, created.issue.id, [tag.id], now=CLOCK)
    session.commit()
    before = len(
        [
            row
            for row in session.exec(select(IssueActivity)).all()
            if row.event_type in {ACTIVITY_TAG_ADDED, ACTIVITY_TAG_REMOVED}
        ]
    )
    archive_issue(session, created.issue.id, now=LATER)
    session.commit()
    assert [item.tag_id for item in session.exec(select(IssueTag)).all()] == [tag.id]
    restore_issue(session, created.issue.id, now=datetime(2026, 8, 3, 12, 0, 0))
    session.commit()
    assert [item.tag_id for item in session.exec(select(IssueTag)).all()] == [tag.id]
    after = [
        row
        for row in session.exec(select(IssueActivity)).all()
        if row.event_type in {ACTIVITY_TAG_ADDED, ACTIVITY_TAG_REMOVED}
    ]
    assert len(after) == before


def test_delete_archived_removes_issuetag_active_rejected(session):
    created = create_issue(session, VALID, now=CLOCK)
    tag = create_or_get_tag(session, "API").tag
    session.commit()
    set_issue_tags(session, created.issue.id, [tag.id], now=CLOCK)
    session.commit()
    issue_id = created.issue.id
    assert delete_issue(session, issue_id).status == "invalid_state"
    assert session.exec(select(IssueTag)).first() is not None
    archive_issue(session, issue_id, now=LATER)
    session.commit()
    assert delete_issue(session, issue_id).status == "deleted"
    session.commit()
    assert session.get(Issue, issue_id) is None
    assert session.exec(select(IssueTag)).first() is None
    assert session.get(Tag, tag.id) is not None


def test_batch_tags_alphabetical_no_n_plus_one(seeded_session):
    tags = tags_by_issue_ids(seeded_session, [3, 4, 20])
    assert [tag.name for tag in tags[3]] == ["Accessibility", "Mobile"]
    assert tags[4] == []
    assert [tag.name for tag in tags[20]] == ["API", "Regression"]
    assert [tag.name for tag in list_tags(seeded_session)] == [
        "Accessibility",
        "API",
        "Customer Reported",
        "Data Quality",
        "Mobile",
        "Regression",
        "Tech Debt",
    ]


def test_tag_filter_active_archived_combinations_and_no_duplication(seeded_session):
    regression = _ids(seeded_session, IssueFilters(tag_filter=1))
    assert regression == [19, 8, 10, 20, 22]
    assert len(regression) == len(set(regression))
    mobile = _ids(seeded_session, IssueFilters(tag_filter=5))
    assert 3 in mobile
    assert mobile.count(3) == 1
    archived_debt = _ids(
        seeded_session,
        IssueFilters(tag_filter=3, scope_filter=SCOPE_ARCHIVED),
    )
    assert set(archived_debt) == {29, 30}
    combined = _ids(
        seeded_session,
        IssueFilters(tag_filter=1, status_filter="In Progress"),
    )
    assert combined == [19, 10]
    missing = _ids(seeded_session, IssueFilters(tag_filter=9999))
    assert missing == []
    search_tag_name = _ids(seeded_session, IssueFilters(search_query="Regression"))
    assert search_tag_name == []


def test_tag_url_round_trip_invalid_and_canonical_order():
    original = IssueFilters(
        search_query="cate",
        status_filter="Open",
        priority_filter="Critical",
        category_filter="Backend",
        assignee_filter="Unassigned",
        tag_filter=4,
        sort_option="Oldest",
        scope_filter=SCOPE_ARCHIVED,
        view=VIEW_BOARD,
    )
    path = issues_path(original)
    assert parse_issue_query(path.split("?", 1)[1]) == original
    keys = [item.split("=", 1)[0] for item in path.split("?", 1)[1].split("&")]
    assert keys == list(PARAM_ORDER)
    assert parse_issue_params({"tag": ""}).tag_filter is None
    assert parse_issue_params({"tag": "bug"}).tag_filter is None
    assert parse_issue_params({"tag": "1.5"}).tag_filter is None
    assert parse_issue_params({"tag": "9999"}).tag_filter == 9999
    assert issues_path(IssueFilters(tag_filter=4)) == "/issues?tag=4"


def test_tag_clear_saved_views_and_archived_board(seeded_session):
    tagged = IssueFilters(tag_filter=1, search_query="login", view=VIEW_BOARD)
    cleared = cleared_issue_filters(tagged)
    assert cleared.tag_filter is None
    assert cleared.view == VIEW_BOARD
    assert saved_view_name(IssueFilters(tag_filter=1)) == ""
    for name in (
        "All",
        "Critical",
        "Unassigned",
        "Recently Updated",
        "Resolved",
        "Archived",
    ):
        preset = filters_from_saved_view(name, view=VIEW_BOARD)
        assert preset is not None
        assert preset.tag_filter is None
    archived_board = IssueFilters(
        tag_filter=3, scope_filter=SCOPE_ARCHIVED, view=VIEW_BOARD
    )
    assert issues_path(archived_board) == "/issues?tag=3&scope=archived&view=board"
    assert set(_ids(seeded_session, archived_board)) == {29, 30}


def test_tag_activity_display_hides_ids():
    added = to_activity_row(
        IssueActivity(
            id=1,
            issue_id=1,
            event_type=ACTIVITY_TAG_ADDED,
            new_value="Regression",
            created_at=CLOCK,
        ),
        _stamp,
    )
    removed = to_activity_row(
        IssueActivity(
            id=2,
            issue_id=1,
            event_type=ACTIVITY_TAG_REMOVED,
            old_value="Tech Debt",
            created_at=CLOCK,
        ),
        _stamp,
    )
    assert added["summary"] == "Tag added: Regression"
    assert added["show_values"] is False
    assert added["old_value"] == ""
    assert added["new_value"] == ""
    assert removed["summary"] == "Tag removed: Tech Debt"
    assert removed["show_values"] is False
    assert "1" not in added["summary"]


def test_csv_tags_column_empty_single_multiple_filtered(seeded_session):
    assert CSV_COLUMNS[-3] == "Tags"
    assert CSV_COLUMNS[-1] == "Milestone"
    tags_map = tags_by_issue_ids(seeded_session, [4, 8, 3])
    rows = [
        seeded_session.get(Issue, 4),
        seeded_session.get(Issue, 8),
        seeded_session.get(Issue, 3),
    ]
    text = issues_csv(rows, tags_map)
    parsed = list(csv.reader(io.StringIO(text)))
    tag_index = parsed[0].index("Tags")
    assert parsed[0][tag_index] == "Tags"
    cells = {int(row[0]): row[tag_index] for row in parsed[1:]}
    assert cells[4] == ""
    assert cells[8] == "Regression"
    assert cells[3] == "Accessibility; Mobile"
    filtered_rows = list(
        seeded_session.exec(
            filtered_issue_statement(*IssueFilters(tag_filter=1).as_tuple())
        ).all()
    )
    filtered_map = tags_by_issue_ids(
        seeded_session, [row.id for row in filtered_rows if row.id is not None]
    )
    exported = issues_csv(filtered_rows, filtered_map)
    exported_ids = [int(row[0]) for row in csv.reader(io.StringIO(exported)) if row[0] != "ID"]
    assert exported_ids == [row.id for row in filtered_rows]
    assert exported_ids == [19, 8, 10, 20, 22]


def test_multi_tag_issue_does_not_multiply_kpis(seeded_session):
    baseline = status_summary(seeded_session)
    baseline_critical = critical_unresolved(seeded_session)
    baseline_unresolved = unresolved_issue_rows(seeded_session)
    baseline_priority = unresolved_priority_counts(seeded_session)
    extra_names = ["KPI-A", "KPI-B", "KPI-C"]
    tags = [create_or_get_tag(seeded_session, name).tag for name in extra_names]
    seeded_session.commit()
    set_issue_tags(
        seeded_session,
        1,
        [tag.id for tag in tags],
        now=datetime(2026, 9, 14, 11, 0, 0),
    )
    seeded_session.commit()
    assert status_summary(seeded_session) == baseline
    assert critical_unresolved(seeded_session) == baseline_critical
    assert unresolved_issue_rows(seeded_session) == baseline_unresolved
    assert unresolved_priority_counts(seeded_session) == baseline_priority


def test_demo_tag_counts_and_stable_ids(seeded_session):
    tags = list(seeded_session.exec(select(Tag)).all())
    links = list(seeded_session.exec(select(IssueTag)).all())
    activity = list(seeded_session.exec(select(IssueActivity)).all())
    issues = list(seeded_session.exec(select(Issue)).all())
    assert len(issues) == 30
    assert len(tags) == 7
    assert len(links) == 24
    assert len(activity) == 102
    assert {(tag.id, tag.name) for tag in tags} == set(DEMO_TAGS)
    assert {(link.issue_id, link.tag_id) for link in links} == set(DEMO_ISSUE_TAGS)
    untagged = {
        issue.id
        for issue in issues
        if issue.id not in {link.issue_id for link in links}
    }
    assert untagged == {4, 12, 14, 15, 23, 24, 25, 26, 27}
    tag_events = [
        row
        for row in activity
        if row.event_type in {ACTIVITY_TAG_ADDED, ACTIVITY_TAG_REMOVED}
    ]
    tag_events.sort(key=lambda row: (row.created_at, row.id or 0))
    assert len(tag_events) == 5
    by_issue: dict[int, list[tuple[str, str | None, str | None]]] = {}
    for row in tag_events:
        by_issue.setdefault(row.issue_id, []).append(
            (row.event_type, row.old_value, row.new_value)
        )
    assert by_issue[8] == [
        (ACTIVITY_TAG_ADDED, None, "Tech Debt"),
        (ACTIVITY_TAG_REMOVED, "Tech Debt", None),
        (ACTIVITY_TAG_ADDED, None, "Regression"),
    ]
    assert by_issue[10] == [(ACTIVITY_TAG_ADDED, None, "Regression")]
    assert by_issue[20] == [(ACTIVITY_TAG_ADDED, None, "API")]


def test_tag_normalized_unique_constraint(session):
    session.add(Tag(name="Regression", normalized_name="regression"))
    session.commit()
    session.add(Tag(name="REGRESSION", normalized_name="regression"))
    try:
        session.commit()
        raise AssertionError("expected unique normalized_name")
    except IntegrityError:
        session.rollback()


def test_filters_active_tag_not_in_defaults():
    assert DEFAULT_FILTERS.tag_filter is None
    assert IssueFilters(tag_filter=1).as_tuple()[5] == 1
    assert saved_view_name(IssueFilters(tag_filter=1)) == ""
    query = issue_filters_query(
        IssueFilters(
            search_query="q",
            status_filter="Open",
            priority_filter="High",
            category_filter="Backend",
            assignee_filter="Unassigned",
            tag_filter=2,
            sort_option="Oldest",
            scope_filter=SCOPE_ARCHIVED,
            view=VIEW_BOARD,
        )
    )
    assert list(dict.fromkeys(item.split("=")[0] for item in query.split("&"))) == list(
        PARAM_ORDER
    )
