"""Canonical Issues URL parse/serialize and query-population consistency."""

from urllib.parse import parse_qsl, urlsplit

from trackr.constants import (
    DEFAULT_SORT,
    FILTER_ALL,
    FILTER_UNASSIGNED,
    FILTER_UNRESOLVED,
    SAVED_VIEW_FILTERS,
    SCOPE_ACTIVE,
    SCOPE_ARCHIVED,
)
from trackr.issue_csv import issues_csv
from trackr.issues_filters import (
    DEFAULT_FILTERS,
    PARAM_ORDER,
    PULSE_CRITICAL_PATH,
    PULSE_UNRESOLVED_PATH,
    VIEW_BOARD,
    VIEW_TABLE,
    IssueFilters,
    cleared_issue_filters,
    filters_from_saved_view,
    issue_filters_query,
    issues_path,
    parse_issue_params,
    parse_issue_query,
    saved_view_name,
)
from trackr.queries.issues import filtered_issue_statement


def _ids(session, filters: IssueFilters) -> list[int]:
    rows = list(
        session.exec(
            filtered_issue_statement(
                filters.search_query,
                filters.status_filter,
                filters.priority_filter,
                filters.category_filter,
                filters.assignee_filter,
                filters.sort_option,
                filters.scope_filter,
            )
        ).all()
    )
    return [row.id for row in rows]


def test_defaults_round_trip():
    assert parse_issue_params({}) == DEFAULT_FILTERS
    assert issues_path(DEFAULT_FILTERS) == "/issues"
    assert issue_filters_query(DEFAULT_FILTERS) == ""


def test_status_slugs():
    assert parse_issue_params({"status": "open"}).status_filter == "Open"
    assert parse_issue_params({"status": "in_progress"}).status_filter == "In Progress"
    assert parse_issue_params({"status": "resolved"}).status_filter == "Resolved"
    assert parse_issue_params({"status": "unresolved"}).status_filter == FILTER_UNRESOLVED
    assert issues_path(IssueFilters(status_filter="Open")) == "/issues?status=open"
    assert (
        issues_path(IssueFilters(status_filter="In Progress"))
        == "/issues?status=in_progress"
    )


def test_priority_category_assignee_sort_slugs():
    assert parse_issue_params({"priority": "critical"}).priority_filter == "Critical"
    assert parse_issue_params({"category": "backend"}).category_filter == "Backend"
    assert (
        parse_issue_params({"assignee": "unassigned"}).assignee_filter
        == FILTER_UNASSIGNED
    )
    assert (
        parse_issue_params({"sort": "recently_updated"}).sort_option
        == "Recently Updated"
    )
    assert (
        issues_path(IssueFilters(priority_filter="Critical"))
        == "/issues?priority=critical"
    )
    assert (
        issues_path(IssueFilters(category_filter="Backend"))
        == "/issues?category=backend"
    )
    assert (
        issues_path(IssueFilters(assignee_filter=FILTER_UNASSIGNED))
        == "/issues?assignee=unassigned"
    )
    assert (
        issues_path(IssueFilters(sort_option="Recently Updated"))
        == "/issues?sort=recently_updated"
    )


def test_filters_round_trip():
    original = IssueFilters(
        search_query="login session",
        status_filter=FILTER_UNRESOLVED,
        priority_filter="Critical",
        category_filter="Authentication",
        assignee_filter=FILTER_UNASSIGNED,
        sort_option="Oldest",
    )
    path = issues_path(original)
    parsed = parse_issue_query(urlsplit(path).query)
    assert parsed == original


def test_search_special_characters_round_trip():
    samples = (
        "search",
        "cate",
        "login session",
        "café",
        "O'Reilly",
        "%",
        "_",
        "a+b",
        "a&b",
        "what?",
    )
    for text in samples:
        path = issues_path(IssueFilters(search_query=text))
        parsed = parse_issue_query(urlsplit(path).query)
        assert parsed.search_query == text, text


def test_invalid_and_unknown_values_are_defaults():
    parsed = parse_issue_params(
        {
            "status": "banana",
            "priority": "extreme",
            "category": "whatever",
            "sort": "random",
            "assignee": "priya_shah",
            "tag": "bug",
        }
    )
    assert parsed == DEFAULT_FILTERS
    empties = parse_issue_params(
        {
            "q": "",
            "status": "",
            "priority": " ",
            "category": None,
            "assignee": "",
            "sort": "",
        }
    )
    assert empties == DEFAULT_FILTERS
    assert parse_issue_params({"assignee": "Priya Shah"}) == DEFAULT_FILTERS


def test_defaults_omitted_and_parameter_order():
    path = issues_path(
        IssueFilters(
            search_query="cate",
            status_filter=FILTER_UNRESOLVED,
            priority_filter="Critical",
            category_filter="Backend",
            assignee_filter=FILTER_UNASSIGNED,
            sort_option="Recently Updated",
        )
    )
    keys = [key for key, _ in parse_qsl(urlsplit(path).query, keep_blank_values=True)]
    assert keys == [key for key in PARAM_ORDER if key not in ("view", "scope")]
    assert "newest" not in path
    assert "all" not in path
    assert issues_path(IssueFilters(sort_option="Newest")) == "/issues"
    assert issues_path(IssueFilters(status_filter=FILTER_ALL)) == "/issues"


def test_saved_view_canonical_urls():
    expected = {
        "All": "/issues",
        "Critical": "/issues?status=unresolved&priority=critical",
        "Unassigned": "/issues?status=unresolved&assignee=unassigned",
        "Recently Updated": "/issues?sort=recently_updated",
        "Resolved": "/issues?status=resolved",
        "Archived": "/issues?scope=archived",
    }
    for name, url in expected.items():
        filters = filters_from_saved_view(name)
        assert filters is not None
        assert filters.as_tuple() == SAVED_VIEW_FILTERS[name]
        assert issues_path(filters) == url
        assert saved_view_name(filters) == name
    mixed = IssueFilters(status_filter=FILTER_UNRESOLVED, search_query="cate")
    assert saved_view_name(mixed) == ""


def test_pulse_paths():
    assert PULSE_UNRESOLVED_PATH == "/issues?status=unresolved"
    assert PULSE_CRITICAL_PATH == "/issues?status=unresolved&priority=critical"
    assert saved_view_name(parse_issue_query(urlsplit(PULSE_CRITICAL_PATH).query)) == (
        "Critical"
    )


def test_query_and_csv_match_manual_labels(seeded_session):
    path = "/issues?status=unresolved&priority=critical"
    parsed = parse_issue_query(urlsplit(path).query)
    manual = IssueFilters(
        search_query="",
        status_filter=FILTER_UNRESOLVED,
        priority_filter="Critical",
        category_filter=FILTER_ALL,
        assignee_filter=FILTER_ALL,
        sort_option=DEFAULT_SORT,
    )
    parsed_ids = _ids(seeded_session, parsed)
    manual_ids = _ids(seeded_session, manual)
    assert parsed_ids == manual_ids
    assert parsed_ids
    parsed_rows = list(
        seeded_session.exec(
            filtered_issue_statement(*parsed.as_tuple())
        ).all()
    )
    manual_rows = list(
        seeded_session.exec(
            filtered_issue_statement(*manual.as_tuple())
        ).all()
    )
    assert issues_csv(parsed_rows) == issues_csv(manual_rows)


def test_view_board_urls_and_invalid_fallback():
    assert issues_path(DEFAULT_FILTERS) == "/issues"
    assert "view=" not in issues_path(IssueFilters(view=VIEW_TABLE))
    assert issues_path(IssueFilters(view=VIEW_BOARD)) == "/issues?view=board"
    assert parse_issue_params({"view": "board"}).view == VIEW_BOARD
    assert parse_issue_params({"view": "table"}).view == VIEW_TABLE
    assert parse_issue_params({"view": "banana"}).view == VIEW_TABLE
    assert parse_issue_params({"view": ""}).view == VIEW_TABLE
    board = IssueFilters(
        status_filter=FILTER_UNRESOLVED,
        priority_filter="Critical",
        view=VIEW_BOARD,
    )
    path = issues_path(board)
    assert path == "/issues?status=unresolved&priority=critical&view=board"
    assert parse_issue_query(urlsplit(path).query) == board
    keys = [key for key, _ in parse_qsl(urlsplit(path).query, keep_blank_values=True)]
    assert keys == ["status", "priority", "view"]
    assert keys[-1] == "view"
    assert list(PARAM_ORDER)[-1] == "view"


def test_scope_urls_and_invalid_fallback():
    assert issues_path(DEFAULT_FILTERS) == "/issues"
    assert "scope=" not in issues_path(IssueFilters(scope_filter=SCOPE_ACTIVE))
    assert issues_path(IssueFilters(scope_filter=SCOPE_ARCHIVED)) == "/issues?scope=archived"
    assert parse_issue_params({"scope": "archived"}).scope_filter == SCOPE_ARCHIVED
    assert parse_issue_params({"scope": "banana"}).scope_filter == SCOPE_ACTIVE
    assert parse_issue_params({"scope": ""}).scope_filter == SCOPE_ACTIVE
    archived_board = IssueFilters(scope_filter=SCOPE_ARCHIVED, view=VIEW_BOARD)
    path = issues_path(archived_board)
    assert path == "/issues?scope=archived&view=board"
    assert parse_issue_query(urlsplit(path).query) == archived_board
    keys = [key for key, _ in parse_qsl(urlsplit(path).query, keep_blank_values=True)]
    assert keys == ["scope", "view"]
    original = IssueFilters(
        search_query="login",
        status_filter="Resolved",
        scope_filter=SCOPE_ARCHIVED,
        sort_option="Oldest",
    )
    assert parse_issue_query(urlsplit(issues_path(original)).query) == original


def test_saved_view_and_clear_preserve_board():
    critical = filters_from_saved_view("Critical", view=VIEW_BOARD)
    assert critical is not None
    assert critical.as_tuple() == SAVED_VIEW_FILTERS["Critical"]
    assert critical.view == VIEW_BOARD
    assert (
        issues_path(critical)
        == "/issues?status=unresolved&priority=critical&view=board"
    )
    assert saved_view_name(critical) == "Critical"
    table_critical = filters_from_saved_view("Critical")
    assert table_critical is not None
    assert saved_view_name(table_critical) == saved_view_name(critical)
    resolved = filters_from_saved_view("Resolved", view=VIEW_BOARD)
    assert resolved is not None
    assert issues_path(resolved) == "/issues?status=resolved&view=board"
    cleared = cleared_issue_filters(IssueFilters(view=VIEW_BOARD, search_query="cate"))
    assert cleared.as_tuple() == DEFAULT_FILTERS.as_tuple()
    assert cleared.view == VIEW_BOARD
    assert issues_path(cleared) == "/issues?view=board"
    assert issues_path(cleared_issue_filters(DEFAULT_FILTERS)) == "/issues"
    archived_table = IssueFilters(
        scope_filter=SCOPE_ARCHIVED, search_query="zzzz", status_filter="Open"
    )
    cleared_archived = cleared_issue_filters(archived_table)
    assert cleared_archived.scope_filter == SCOPE_ARCHIVED
    assert cleared_archived.view == VIEW_TABLE
    assert issues_path(cleared_archived) == "/issues?scope=archived"
    archived_board = IssueFilters(
        scope_filter=SCOPE_ARCHIVED,
        view=VIEW_BOARD,
        priority_filter="Critical",
    )
    cleared_board = cleared_issue_filters(archived_board)
    assert issues_path(cleared_board) == "/issues?scope=archived&view=board"
    archived_saved = filters_from_saved_view("Archived", view=VIEW_BOARD)
    assert archived_saved is not None
    assert issues_path(archived_saved) == "/issues?scope=archived&view=board"
    assert saved_view_name(archived_saved) == "Archived"


def test_board_view_does_not_change_csv_population(seeded_session):
    table = IssueFilters(status_filter=FILTER_UNRESOLVED, priority_filter="Critical")
    board = table.with_updates(view=VIEW_BOARD)
    assert _ids(seeded_session, table) == _ids(seeded_session, board)


def test_search_url_matches_manual_search(seeded_session):
    parsed = parse_issue_params({"q": "cate"})
    manual = IssueFilters(search_query="cate")
    assert _ids(seeded_session, parsed) == _ids(seeded_session, manual)


def test_active_and_archived_scope_populations(seeded_session):
    active = _ids(seeded_session, IssueFilters())
    archived = _ids(seeded_session, IssueFilters(scope_filter=SCOPE_ARCHIVED))
    assert len(active) == 28
    assert set(archived) == {29, 30}
    assert set(active).isdisjoint(archived)
    assert 29 not in active
    assert 30 not in active


def test_archived_scope_composes_with_filters(seeded_session):
    resolved = _ids(
        seeded_session,
        IssueFilters(scope_filter=SCOPE_ARCHIVED, status_filter="Resolved"),
    )
    open_ids = _ids(
        seeded_session,
        IssueFilters(scope_filter=SCOPE_ARCHIVED, status_filter="Open"),
    )
    assert resolved == [29]
    assert open_ids == [30]
    high = _ids(
        seeded_session,
        IssueFilters(scope_filter=SCOPE_ARCHIVED, priority_filter="High"),
    )
    assert high == [29]
    data = _ids(
        seeded_session,
        IssueFilters(scope_filter=SCOPE_ARCHIVED, category_filter="Data"),
    )
    assert data == [29]
    unassigned = _ids(
        seeded_session,
        IssueFilters(scope_filter=SCOPE_ARCHIVED, assignee_filter=FILTER_UNASSIGNED),
    )
    assert unassigned == [30]
    search = _ids(
        seeded_session,
        IssueFilters(scope_filter=SCOPE_ARCHIVED, search_query="Nightly"),
    )
    assert search == [29]
    none = _ids(
        seeded_session,
        IssueFilters(scope_filter=SCOPE_ARCHIVED, search_query="zzzz"),
    )
    assert none == []
    oldest = _ids(
        seeded_session,
        IssueFilters(scope_filter=SCOPE_ARCHIVED, sort_option="Oldest"),
    )
    newest = _ids(
        seeded_session,
        IssueFilters(scope_filter=SCOPE_ARCHIVED, sort_option="Newest"),
    )
    assert oldest == [29, 30]
    assert newest == [30, 29]


def test_csv_uses_canonical_scope(seeded_session):
    active_rows = list(
        seeded_session.exec(filtered_issue_statement(*IssueFilters().as_tuple())).all()
    )
    archived_rows = list(
        seeded_session.exec(
            filtered_issue_statement(
                *IssueFilters(scope_filter=SCOPE_ARCHIVED).as_tuple()
            )
        ).all()
    )
    assert [row.id for row in active_rows] == _ids(seeded_session, IssueFilters())
    assert {row.id for row in archived_rows} == {29, 30}
    assert "archived_at" not in issues_csv(active_rows).splitlines()[0]
