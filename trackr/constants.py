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
STATUS_FILTERS = (FILTER_ALL,) + STATUSES
PRIORITY_FILTERS = (FILTER_ALL,) + PRIORITIES
CATEGORY_FILTERS = (FILTER_ALL,) + CATEGORIES

SORT_OPTIONS = ("Newest", "Oldest", "Recently Updated", "Priority")
DEFAULT_SORT = "Newest"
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
