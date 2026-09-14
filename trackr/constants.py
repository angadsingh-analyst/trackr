"""Allowed values for issue fields."""

STATUSES = ("Open", "In Progress", "Resolved")
PRIORITIES = ("Low", "Medium", "High", "Critical")
CATEGORIES = (
    "Frontend",
    "Backend",
    "Data",
    "Authentication",
    "Performance",
    "General",
)

DEFAULT_STATUS = "Open"
DEFAULT_PRIORITY = "Medium"
DEFAULT_CATEGORY = "General"

FILTER_ALL = "All"
FILTER_UNRESOLVED = "Unresolved"
FILTER_UNASSIGNED = "Unassigned"
SCOPE_ACTIVE = "Active"
SCOPE_ARCHIVED = "Archived"
SCOPE_FILTERS = (SCOPE_ACTIVE, SCOPE_ARCHIVED)
DEFAULT_SCOPE = SCOPE_ACTIVE
STATUS_FILTERS = (FILTER_ALL, FILTER_UNRESOLVED) + STATUSES
PRIORITY_FILTERS = (FILTER_ALL,) + PRIORITIES
CATEGORY_FILTERS = (FILTER_ALL,) + CATEGORIES
ASSIGNEE_FILTERS = (FILTER_ALL, FILTER_UNASSIGNED)

SORT_OPTIONS = ("Newest", "Oldest", "Recently Updated", "Priority")
DEFAULT_SORT = "Newest"

# (search, status, priority, category, assignee, sort, scope)
SAVED_VIEW_FILTERS: dict[str, tuple[str, str, str, str, str, str, str]] = {
    "All": (
        "",
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        DEFAULT_SORT,
        SCOPE_ACTIVE,
    ),
    "Critical": (
        "",
        FILTER_UNRESOLVED,
        "Critical",
        FILTER_ALL,
        FILTER_ALL,
        DEFAULT_SORT,
        SCOPE_ACTIVE,
    ),
    "Unassigned": (
        "",
        FILTER_UNRESOLVED,
        FILTER_ALL,
        FILTER_ALL,
        FILTER_UNASSIGNED,
        DEFAULT_SORT,
        SCOPE_ACTIVE,
    ),
    "Recently Updated": (
        "",
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        "Recently Updated",
        SCOPE_ACTIVE,
    ),
    "Resolved": (
        "",
        "Resolved",
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        DEFAULT_SORT,
        SCOPE_ACTIVE,
    ),
    "Archived": (
        "",
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        DEFAULT_SORT,
        SCOPE_ARCHIVED,
    ),
}
SAVED_VIEW_NAMES = tuple(SAVED_VIEW_FILTERS)
PRIORITY_SORT_ORDER = ("Critical", "High", "Medium", "Low")

TITLE_MAX_LENGTH = 200

ACTIVITY_CREATED = "created"
ACTIVITY_FIELD_CHANGED = "field_changed"
ACTIVITY_ARCHIVED = "archived"
ACTIVITY_RESTORED = "restored"
TRACKABLE_FIELDS = (
    "title",
    "description",
    "status",
    "priority",
    "category",
    "assignee",
)
ACTIVITY_FIELD_LABELS = {
    "title": "Title",
    "description": "Description",
    "status": "Status",
    "priority": "Priority",
    "category": "Category",
    "assignee": "Assignee",
}
