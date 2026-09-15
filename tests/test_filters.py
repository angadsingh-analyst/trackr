"""Filter, sort, and saved-view populations on the canonical seed."""

from trackr.constants import (
    DEFAULT_SORT,
    FILTER_ALL,
    FILTER_UNASSIGNED,
    FILTER_UNRESOLVED,
    SAVED_VIEW_FILTERS,
    SCOPE_ACTIVE,
)
from trackr.queries.issues import filtered_issue_statement


def _query(
    session,
    search,
    status,
    priority,
    category,
    assignee,
    sort,
    scope=SCOPE_ACTIVE,
    tag=None,
):
    rows = list(
        session.exec(
            filtered_issue_statement(
                search, status, priority, category, assignee, tag, sort, scope
            )
        ).all()
    )
    return [row.id for row in rows], rows


def test_status_in_progress(seeded_session):
    ids, rows = _query(
        seeded_session,
        "",
        "In Progress",
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        DEFAULT_SORT,
    )
    assert len(ids) == 8
    assert all(row.status == "In Progress" for row in rows)


def test_status_resolved(seeded_session):
    ids, rows = _query(
        seeded_session, "", "Resolved", FILTER_ALL, FILTER_ALL, FILTER_ALL, DEFAULT_SORT
    )
    assert len(ids) == 10
    assert all(row.status == "Resolved" for row in rows)


def test_status_open(seeded_session):
    ids, rows = _query(
        seeded_session, "", "Open", FILTER_ALL, FILTER_ALL, FILTER_ALL, DEFAULT_SORT
    )
    assert len(ids) == 10
    assert all(row.status == "Open" for row in rows)


def test_unresolved_excludes_resolved(seeded_session):
    ids, rows = _query(
        seeded_session,
        "",
        FILTER_UNRESOLVED,
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        DEFAULT_SORT,
    )
    assert len(ids) == 18
    assert all(row.status != "Resolved" for row in rows)


def test_priority_critical(seeded_session):
    _, rows = _query(
        seeded_session, "", FILTER_ALL, "Critical", FILTER_ALL, FILTER_ALL, DEFAULT_SORT
    )
    assert all(row.priority == "Critical" for row in rows)
    assert len(rows) == 5


def test_category_authentication(seeded_session):
    _, rows = _query(
        seeded_session,
        "",
        FILTER_ALL,
        FILTER_ALL,
        "Authentication",
        FILTER_ALL,
        DEFAULT_SORT,
    )
    assert all(row.category == "Authentication" for row in rows)
    assert len(rows) == 4


def test_assignee_named(seeded_session):
    _, rows = _query(
        seeded_session,
        "",
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        "Priya Shah",
        DEFAULT_SORT,
    )
    # Named assignee is not a first-class filter today — only Unassigned is.
    # This documents current query behaviour: unknown assignee values are ignored.
    assert len(rows) == 28


def test_unassigned(seeded_session):
    _, rows = _query(
        seeded_session,
        "",
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        FILTER_UNASSIGNED,
        DEFAULT_SORT,
    )
    assert all(not row.assignee for row in rows)
    assert len(rows) == 4


def test_sort_newest_and_oldest(seeded_session):
    newest_ids, newest = _query(
        seeded_session, "", FILTER_ALL, FILTER_ALL, FILTER_ALL, FILTER_ALL, "Newest"
    )
    oldest_ids, oldest = _query(
        seeded_session, "", FILTER_ALL, FILTER_ALL, FILTER_ALL, FILTER_ALL, "Oldest"
    )
    assert newest[0].created_at >= newest[-1].created_at
    assert oldest[0].created_at <= oldest[-1].created_at
    assert newest_ids != oldest_ids
    assert set(newest_ids) == set(oldest_ids)


def test_sort_recently_updated(seeded_session):
    _, rows = _query(
        seeded_session,
        "",
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        "Recently Updated",
    )
    times = [row.updated_at for row in rows]
    assert times == sorted(times, reverse=True)


def test_sort_priority(seeded_session):
    _, rows = _query(
        seeded_session, "", FILTER_ALL, FILTER_ALL, FILTER_ALL, FILTER_ALL, "Priority"
    )
    order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    ranks = [order[row.priority] for row in rows]
    assert ranks == sorted(ranks)


def test_sort_due_date_dated_first(seeded_session):
    ids, rows = _query(
        seeded_session, "", FILTER_ALL, FILTER_ALL, FILTER_ALL, FILTER_ALL, "Due date"
    )
    dated = [row for row in rows if row.due_date is not None]
    undated = [row for row in rows if row.due_date is None]
    assert [row.id for row in dated] + [row.id for row in undated] == ids
    assert [row.due_date for row in dated] == sorted(row.due_date for row in dated)
    assert all(row.due_date is not None for row in dated)
    assert undated


def test_saved_views(seeded_session):
    expected_counts = {
        "All": 28,
        "Critical": 3,
        "Unassigned": 4,
        "Recently Updated": 28,
        "Resolved": 10,
        "Archived": 2,
    }
    for name, filters in SAVED_VIEW_FILTERS.items():
        search, status, priority, category, assignee, tag, sort, scope = filters
        ids, rows = _query(
            seeded_session,
            search,
            status,
            priority,
            category,
            assignee,
            sort,
            scope,
            tag,
        )
        assert len(ids) == expected_counts[name], name
        if name == "Critical":
            assert all(
                row.priority == "Critical" and row.status != "Resolved" for row in rows
            )
            assert all(row.archived_at is None for row in rows)
        if name == "Unassigned":
            assert all(not row.assignee and row.status != "Resolved" for row in rows)
            assert all(row.archived_at is None for row in rows)
        if name == "Resolved":
            assert all(row.status == "Resolved" for row in rows)
            assert all(row.archived_at is None for row in rows)
        if name == "All":
            assert all(row.archived_at is None for row in rows)
        if name == "Archived":
            assert all(row.archived_at is not None for row in rows)
            assert {row.id for row in rows} == {29, 30}
