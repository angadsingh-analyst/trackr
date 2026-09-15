"""Canonical Issues filter state and URL representation. No I/O."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Mapping
from urllib.parse import parse_qsl, urlencode

from trackr.constants import (
    CATEGORIES,
    DEFAULT_SCOPE,
    DEFAULT_SORT,
    FILTER_ALL,
    FILTER_UNASSIGNED,
    FILTER_UNRESOLVED,
    PRIORITIES,
    SAVED_VIEW_FILTERS,
    SCOPE_ARCHIVED,
)

PARAM_ORDER = (
    "q",
    "status",
    "priority",
    "category",
    "assignee",
    "tag",
    "sort",
    "scope",
    "view",
)
ISSUES_PATH = "/issues"
VIEW_TABLE = "Table"
VIEW_BOARD = "Board"
VIEW_TO_SLUG = {VIEW_BOARD: "board"}
SLUG_TO_VIEW = {slug: label for label, slug in VIEW_TO_SLUG.items()}

STATUS_TO_SLUG = {
    "Open": "open",
    "In Progress": "in_progress",
    "Resolved": "resolved",
    FILTER_UNRESOLVED: "unresolved",
}
PRIORITY_TO_SLUG = {name: name.lower() for name in PRIORITIES}
CATEGORY_TO_SLUG = {name: name.lower() for name in CATEGORIES}
ASSIGNEE_TO_SLUG = {FILTER_UNASSIGNED: "unassigned"}
SORT_TO_SLUG = {
    "Oldest": "oldest",
    "Recently Updated": "recently_updated",
    "Priority": "priority",
    "Due date": "due_date",
}
SCOPE_TO_SLUG = {SCOPE_ARCHIVED: "archived"}

SLUG_TO_STATUS = {slug: label for label, slug in STATUS_TO_SLUG.items()}
SLUG_TO_PRIORITY = {slug: label for label, slug in PRIORITY_TO_SLUG.items()}
SLUG_TO_CATEGORY = {slug: label for label, slug in CATEGORY_TO_SLUG.items()}
SLUG_TO_ASSIGNEE = {slug: label for label, slug in ASSIGNEE_TO_SLUG.items()}
SLUG_TO_SORT = {slug: label for label, slug in SORT_TO_SLUG.items()}
SLUG_TO_SCOPE = {slug: label for label, slug in SCOPE_TO_SLUG.items()}


@dataclass(frozen=True)
class IssueFilters:
    """Issues filters plus Table/Board presentation. as_tuple is filters only."""

    search_query: str = ""
    status_filter: str = FILTER_ALL
    priority_filter: str = FILTER_ALL
    category_filter: str = FILTER_ALL
    assignee_filter: str = FILTER_ALL
    tag_filter: int | None = None
    sort_option: str = DEFAULT_SORT
    scope_filter: str = DEFAULT_SCOPE
    view: str = VIEW_TABLE

    def as_tuple(self) -> tuple[str, str, str, str, str, int | None, str, str]:
        return (
            self.search_query,
            self.status_filter,
            self.priority_filter,
            self.category_filter,
            self.assignee_filter,
            self.tag_filter,
            self.sort_option,
            self.scope_filter,
        )

    def with_updates(self, **changes: object) -> IssueFilters:
        return replace(self, **changes)


DEFAULT_FILTERS = IssueFilters()


def _label_from_slug(raw: object | None, lookup: dict[str, str], default: str) -> str:
    if raw is None:
        return default
    slug = str(raw).strip().lower()
    if not slug:
        return default
    return lookup.get(slug, default)


def _parse_tag_id(raw: object | None) -> int | None:
    """Keep a parsed integer tag id; drop blank or non-integer values."""
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    try:
        return int(text)
    except ValueError:
        return None


def parse_issue_params(params: Mapping[str, object] | None) -> IssueFilters:
    """Parse untrusted query params into validated IssueFilters."""
    mapping = params or {}
    search = str(mapping.get("q") or "").strip()
    return IssueFilters(
        search_query=search,
        status_filter=_label_from_slug(
            mapping.get("status"), SLUG_TO_STATUS, FILTER_ALL
        ),
        priority_filter=_label_from_slug(
            mapping.get("priority"), SLUG_TO_PRIORITY, FILTER_ALL
        ),
        category_filter=_label_from_slug(
            mapping.get("category"), SLUG_TO_CATEGORY, FILTER_ALL
        ),
        assignee_filter=_label_from_slug(
            mapping.get("assignee"), SLUG_TO_ASSIGNEE, FILTER_ALL
        ),
        tag_filter=_parse_tag_id(mapping.get("tag")),
        sort_option=_label_from_slug(mapping.get("sort"), SLUG_TO_SORT, DEFAULT_SORT),
        scope_filter=_label_from_slug(
            mapping.get("scope"), SLUG_TO_SCOPE, DEFAULT_SCOPE
        ),
        view=_label_from_slug(mapping.get("view"), SLUG_TO_VIEW, VIEW_TABLE),
    )


def parse_issue_query(query: str) -> IssueFilters:
    """Parse a raw query string, including leading '?'."""
    return parse_issue_params(dict(parse_qsl(query.lstrip("?"), keep_blank_values=True)))


def issue_filters_query(filters: IssueFilters) -> str:
    """Return a canonical query string without a leading '?'."""
    items: list[tuple[str, str]] = []
    search = filters.search_query.strip()
    if search:
        items.append(("q", search))
    status_slug = STATUS_TO_SLUG.get(filters.status_filter)
    if status_slug:
        items.append(("status", status_slug))
    priority_slug = PRIORITY_TO_SLUG.get(filters.priority_filter)
    if priority_slug:
        items.append(("priority", priority_slug))
    category_slug = CATEGORY_TO_SLUG.get(filters.category_filter)
    if category_slug:
        items.append(("category", category_slug))
    assignee_slug = ASSIGNEE_TO_SLUG.get(filters.assignee_filter)
    if assignee_slug:
        items.append(("assignee", assignee_slug))
    if filters.tag_filter is not None:
        items.append(("tag", str(filters.tag_filter)))
    sort_slug = SORT_TO_SLUG.get(filters.sort_option)
    if sort_slug:
        items.append(("sort", sort_slug))
    scope_slug = SCOPE_TO_SLUG.get(filters.scope_filter)
    if scope_slug:
        items.append(("scope", scope_slug))
    view_slug = VIEW_TO_SLUG.get(filters.view)
    if view_slug:
        items.append(("view", view_slug))
    ordered = [item for key in PARAM_ORDER for item in items if item[0] == key]
    return urlencode(ordered)


def issues_path(filters: IssueFilters | None = None) -> str:
    """Return /issues or /issues?… with omitted defaults."""
    query = issue_filters_query(filters or DEFAULT_FILTERS)
    if not query:
        return ISSUES_PATH
    return f"{ISSUES_PATH}?{query}"


def saved_view_name(filters: IssueFilters) -> str:
    """Return the SAVED_VIEW_FILTERS name matching filters, or empty."""
    current = filters.as_tuple()
    for name, expected in SAVED_VIEW_FILTERS.items():
        if current == expected:
            return name
    return ""


def filters_from_saved_view(
    name: str, *, view: str = VIEW_TABLE
) -> IssueFilters | None:
    """Build filters from SAVED_VIEW_FILTERS, keeping an explicit view."""
    preset = SAVED_VIEW_FILTERS.get(name)
    if preset is None:
        return None
    search, status, priority, category, assignee, tag, sort, scope = preset
    return IssueFilters(
        search_query=search,
        status_filter=status,
        priority_filter=priority,
        category_filter=category,
        assignee_filter=assignee,
        tag_filter=tag,
        sort_option=sort,
        scope_filter=scope,
        view=view if view in (VIEW_TABLE, VIEW_BOARD) else VIEW_TABLE,
    )


def cleared_issue_filters(filters: IssueFilters) -> IssueFilters:
    """Reset filter/sort fields; preserve archive scope and Table/Board."""
    return DEFAULT_FILTERS.with_updates(
        scope_filter=filters.scope_filter,
        view=filters.view,
    )


PULSE_UNRESOLVED_PATH = issues_path(IssueFilters(status_filter=FILTER_UNRESOLVED))
PULSE_CRITICAL_PATH = issues_path(
    IssueFilters(status_filter=FILTER_UNRESOLVED, priority_filter="Critical")
)
