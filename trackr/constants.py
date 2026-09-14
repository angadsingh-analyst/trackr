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

# (search, status, priority, category, assignee, tag, sort, scope)
SavedViewTuple = tuple[str, str, str, str, str, int | None, str, str]
SAVED_VIEW_FILTERS: dict[str, SavedViewTuple] = {
    "All": (
        "",
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        None,
        DEFAULT_SORT,
        SCOPE_ACTIVE,
    ),
    "Critical": (
        "",
        FILTER_UNRESOLVED,
        "Critical",
        FILTER_ALL,
        FILTER_ALL,
        None,
        DEFAULT_SORT,
        SCOPE_ACTIVE,
    ),
    "Unassigned": (
        "",
        FILTER_UNRESOLVED,
        FILTER_ALL,
        FILTER_ALL,
        FILTER_UNASSIGNED,
        None,
        DEFAULT_SORT,
        SCOPE_ACTIVE,
    ),
    "Recently Updated": (
        "",
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        None,
        "Recently Updated",
        SCOPE_ACTIVE,
    ),
    "Resolved": (
        "",
        "Resolved",
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        None,
        DEFAULT_SORT,
        SCOPE_ACTIVE,
    ),
    "Archived": (
        "",
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        FILTER_ALL,
        None,
        DEFAULT_SORT,
        SCOPE_ARCHIVED,
    ),
}
SAVED_VIEW_NAMES = tuple(SAVED_VIEW_FILTERS)
PRIORITY_SORT_ORDER = ("Critical", "High", "Medium", "Low")

TITLE_MAX_LENGTH = 200
TAG_MAX_LENGTH = 32
TAG_NORMALIZED_MAX_LENGTH = 128
MAX_TAGS_PER_ISSUE = 5
VISIBLE_ISSUE_TAG_CHIPS = 2
TAG_SELECT_PLACEHOLDER = "Add existing tag"
UNKNOWN_TAG_LABEL = "Unknown tag"

ACTIVITY_CREATED = "created"
ACTIVITY_FIELD_CHANGED = "field_changed"
ACTIVITY_ARCHIVED = "archived"
ACTIVITY_RESTORED = "restored"
ACTIVITY_TAG_ADDED = "tag_added"
ACTIVITY_TAG_REMOVED = "tag_removed"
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
