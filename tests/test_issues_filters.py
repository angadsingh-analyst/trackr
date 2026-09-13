"""Canonical Issues URL parse/serialize and query-population consistency."""

from urllib.parse import parse_qsl, urlsplit

from trackr.constants import (
    DEFAULT_SORT,
    FILTER_ALL,
    FILTER_UNASSIGNED,
    FILTER_UNRESOLVED,
    SAVED_VIEW_FILTERS,
)
from trackr.issue_csv import issues_csv
from trackr.issues_filters import (
    DEFAULT_FILTERS,
    PARAM_ORDER,
    PULSE_CRITICAL_PATH,
    PULSE_UNRESOLVED_PATH,
    IssueFilters,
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
            "view": "board",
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
    assert keys == list(PARAM_ORDER)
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


def test_search_url_matches_manual_search(seeded_session):
    parsed = parse_issue_params({"q": "cate"})
    manual = IssueFilters(search_query="cate")
    assert _ids(seeded_session, parsed) == _ids(seeded_session, manual)
