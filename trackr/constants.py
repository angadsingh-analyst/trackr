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
STATUS_FILTERS = (FILTER_ALL, FILTER_UNRESOLVED) + STATUSES
PRIORITY_FILTERS = (FILTER_ALL,) + PRIORITIES
CATEGORY_FILTERS = (FILTER_ALL,) + CATEGORIES
ASSIGNEE_FILTERS = (FILTER_ALL, FILTER_UNASSIGNED)

SORT_OPTIONS = ("Newest", "Oldest", "Recently Updated", "Priority")
DEFAULT_SORT = "Newest"

# (search, status, priority, category, assignee, sort)
SAVED_VIEW_FILTERS: dict[str, tuple[str, str, str, str, str, str]] = {
    "All": ("", FILTER_ALL, FILTER_ALL, FILTER_ALL, FILTER_ALL, DEFAULT_SORT),
    "Critical": (
        "",
        FILTER_UNRESOLVED,
        "Critical",
        FILTER_ALL,
        FILTER_ALL,
        DEFAULT_SORT,
    ),
    "Unassigned": (
        "",
        FILTER_UNRESOLVED,
        FILTER_ALL,
        FILTER_ALL,
        FILTER_UNASSIGNED,
        DEFAULT_SORT,
    ),
    "Recently Updated": (
        "",
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        "Recently Updated",
    ),
    "Resolved": ("", "Resolved", FILTER_ALL, FILTER_ALL, FILTER_ALL, DEFAULT_SORT),
}
SAVED_VIEW_NAMES = tuple(SAVED_VIEW_FILTERS)
PRIORITY_SORT_ORDER = ("Critical", "High", "Medium", "Low")

TITLE_MAX_LENGTH = 200

ACTIVITY_CREATED = "created"
ACTIVITY_FIELD_CHANGED = "field_changed"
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
