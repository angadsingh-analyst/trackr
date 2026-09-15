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

SORT_OPTIONS = ("Newest", "Oldest", "Recently Updated", "Priority", "Due date")
DEFAULT_SORT = "Newest"
SORT_DUE_DATE = "Due date"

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
MILESTONE_NAME_MAX_LENGTH = 80
MILESTONE_DESCRIPTION_MAX_LENGTH = 500
NO_MILESTONE_LABEL = "No milestone"
DUE_SOON_DAYS = 7
DUE_NONE = "none"
DUE_OVERDUE = "overdue"
DUE_TODAY = "due_today"
DUE_SOON = "due_soon"
DUE_UPCOMING = "upcoming"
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
ACTIVITY_RELATION_ADDED = "relation_added"
ACTIVITY_RELATION_REMOVED = "relation_removed"
ACTIVITY_SUBTASK_ADDED = "subtask_added"
ACTIVITY_SUBTASK_REMOVED = "subtask_removed"
ACTIVITY_PARENT_SET = "parent_set"
ACTIVITY_PARENT_REMOVED = "parent_removed"
ACTIVITY_DUE_DATE_SET = "due_date_set"
ACTIVITY_DUE_DATE_CHANGED = "due_date_changed"
ACTIVITY_DUE_DATE_REMOVED = "due_date_removed"
ACTIVITY_MILESTONE_ASSIGNED = "milestone_assigned"
ACTIVITY_MILESTONE_CHANGED = "milestone_changed"
ACTIVITY_MILESTONE_REMOVED = "milestone_removed"

TIMELINE_CATEGORY_ALL = "All"
TIMELINE_CATEGORY_WORKFLOW = "Workflow"
TIMELINE_CATEGORY_PLANNING = "Planning"
TIMELINE_CATEGORY_METADATA = "Metadata"
TIMELINE_CATEGORY_RELATIONSHIPS = "Relationships"
TIMELINE_CATEGORY_LIFECYCLE = "Lifecycle"
TIMELINE_CATEGORIES = (
    TIMELINE_CATEGORY_ALL,
    TIMELINE_CATEGORY_WORKFLOW,
    TIMELINE_CATEGORY_PLANNING,
    TIMELINE_CATEGORY_METADATA,
    TIMELINE_CATEGORY_RELATIONSHIPS,
    TIMELINE_CATEGORY_LIFECYCLE,
)
TIMELINE_EMPTY = {
    TIMELINE_CATEGORY_ALL: "No activity recorded yet.",
    TIMELINE_CATEGORY_WORKFLOW: "No Workflow activity yet.",
    TIMELINE_CATEGORY_PLANNING: "No Planning activity yet.",
    TIMELINE_CATEGORY_METADATA: "No Metadata activity yet.",
    TIMELINE_CATEGORY_RELATIONSHIPS: "No Relationships activity yet.",
    TIMELINE_CATEGORY_LIFECYCLE: "No Lifecycle activity yet.",
}

RELATION_BLOCKS = "blocks"
RELATION_RELATES_TO = "relates_to"
RELATION_DUPLICATES = "duplicates"
RELATION_TYPES = (RELATION_BLOCKS, RELATION_RELATES_TO, RELATION_DUPLICATES)
RELATION_TYPE_MAX_LENGTH = 32
DEFAULT_RELATION_TYPE = RELATION_BLOCKS
RELATION_SELECT_PLACEHOLDER = "Select issue"

RELATION_DISPLAY_BLOCKS = "blocks"
RELATION_DISPLAY_BLOCKED_BY = "blocked_by"
RELATION_DISPLAY_RELATES_TO = "relates_to"
RELATION_DISPLAY_DUPLICATES = "duplicates"
RELATION_DISPLAY_DUPLICATED_BY = "duplicated_by"
RELATION_DISPLAY_KEYS = (
    RELATION_DISPLAY_BLOCKS,
    RELATION_DISPLAY_BLOCKED_BY,
    RELATION_DISPLAY_RELATES_TO,
    RELATION_DISPLAY_DUPLICATES,
    RELATION_DISPLAY_DUPLICATED_BY,
)
RELATION_DISPLAY_LABELS = {
    RELATION_DISPLAY_BLOCKS: "blocks",
    RELATION_DISPLAY_BLOCKED_BY: "blocked by",
    RELATION_DISPLAY_RELATES_TO: "relates to",
    RELATION_DISPLAY_DUPLICATES: "duplicates",
    RELATION_DISPLAY_DUPLICATED_BY: "duplicated by",
}
RELATION_GROUP_TITLES = {
    RELATION_DISPLAY_BLOCKS: "Blocks",
    RELATION_DISPLAY_BLOCKED_BY: "Blocked by",
    RELATION_DISPLAY_RELATES_TO: "Relates to",
    RELATION_DISPLAY_DUPLICATES: "Duplicates",
    RELATION_DISPLAY_DUPLICATED_BY: "Duplicated by",
}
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
