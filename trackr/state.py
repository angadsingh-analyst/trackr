"""Shared application state and database-backed issue loading."""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import TypedDict

import reflex as rx
from sqlmodel import select

from trackr.activity import ActivityRow, DashboardActivityRow, to_activity_row
from trackr.analytics import (
    ActiveIssueRow,
    AssigneeRow,
    CountRow,
    CreatedResolvedRow,
    OldestRow,
    ResolutionPriorityRow,
    TimeRow,
    aging_and_oldest,
    assignee_workload,
    category_breakdown,
    created_vs_resolved,
    critical_unresolved,
    issue_insight_text,
    most_active_issues as load_most_active_issues,
    needs_attention as load_needs_attention,
    oldest_unresolved_age_days,
    priority_breakdown,
    pulse_text,
    recent_activity_feed,
    reopened_issue_count,
    resolution_from_rows,
    resolved_issue_rows,
    status_change_count,
    status_summary,
    unresolved_issue_rows,
    unresolved_priority_counts,
)
from trackr.constants import (
    DEFAULT_CATEGORY,
    DEFAULT_PRIORITY,
    DEFAULT_RELATION_TYPE,
    DEFAULT_SCOPE,
    DEFAULT_SORT,
    DEFAULT_STATUS,
    FILTER_ALL,
    MAX_TAGS_PER_ISSUE,
    NO_MILESTONE_LABEL,
    RELATION_DISPLAY_BLOCKED_BY,
    RELATION_DISPLAY_BLOCKS,
    RELATION_DISPLAY_DUPLICATED_BY,
    RELATION_DISPLAY_DUPLICATES,
    RELATION_DISPLAY_RELATES_TO,
    RELATION_SELECT_PLACEHOLDER,
    SCOPE_ARCHIVED,
    STATUSES,
    TAG_SELECT_PLACEHOLDER,
    TIMELINE_CATEGORIES,
    TIMELINE_CATEGORY_ALL,
    UNKNOWN_TAG_LABEL,
    VISIBLE_ISSUE_TAG_CHIPS,
)
from trackr.board import partition_issue_rows, visible_board_columns
from trackr.issues_filters import (
    VIEW_TABLE,
    IssueFilters,
    cleared_issue_filters,
    filters_from_saved_view,
    issues_path,
    parse_issue_params,
    saved_view_name,
)
from trackr.issue_csv import issues_csv
from trackr.issue_search import description_match_parts, split_match
from trackr.models import Issue, IssueActivity, Milestone, Tag, utc_now
from trackr.planning import (
    calendar_today,
    filter_activity_rows,
    flatten_timeline_groups,
    format_due_label,
    group_activity_rows,
    issue_due_state,
    milestone_due_state,
    parse_iso_date,
    timeline_empty_text,
)
from trackr.queries.issues import filtered_issue_statement, scope_exists_statement
from trackr.queries.milestones import (
    completed_option,
    dashboard_planning_counts,
    issues_for_milestone,
    milestone_by_id,
    milestone_issue_rows,
    milestone_list_rows,
    milestone_options as load_milestone_options,
    milestone_progress,
    milestones_by_ids,
    next_active_milestone,
)
from trackr.queries.relations import RelatedIssueRow, relations_for_issue
from trackr.queries.subtasks import (
    SubtaskRow,
    parent_for_issue,
    subtask_progress,
    subtasks_for_issue,
)
from trackr.queries.tags import list_tags, tags_by_issue_ids
from trackr.services.issues import (
    archive_issue as persist_archive_issue,
    create_issue as persist_new_issue,
    delete_issue as persist_delete_issue,
    restore_issue as persist_restore_issue,
    set_issue_planning as persist_set_planning,
    update_issue as persist_update_issue,
    update_issue_status as persist_update_issue_status,
    validate_issue_form,
)
from trackr.services.milestones import (
    complete_milestone as persist_complete_milestone,
    create_milestone as persist_create_milestone,
    reopen_milestone as persist_reopen_milestone,
    update_milestone as persist_update_milestone,
)
from trackr.services.relations import (
    create_issue_relation as persist_create_relation,
    remove_issue_relation as persist_remove_relation,
)
from trackr.services.subtasks import (
    parent_change_candidates,
    relation_target_candidates,
    set_issue_parent as persist_set_parent,
    subtask_link_candidates,
)
from trackr.services.tags import create_or_get_tag, set_issue_tags

logger = logging.getLogger(__name__)

RECENT_ISSUE_LIMIT = 5
ISSUE_DETAIL_ROUTE = "/issues/[issue_id]"
MILESTONE_DETAIL_ROUTE = "/milestones/[milestone_id]"


class TagChip(TypedDict):
    """Serializable Tag for list, board, detail, and selectors."""

    id: int
    name: str


class IssueRow(TypedDict):
    """Issue fields needed by the dashboard and issues table."""

    id: int
    title: str
    status: str
    priority: str
    category: str
    assignee: str
    created_at: str
    updated_at: str
    match_excerpt: str
    title_prefix: str
    title_hit: str
    title_suffix: str
    excerpt_prefix: str
    excerpt_hit: str
    excerpt_suffix: str
    is_archived: bool
    archived_at: str
    tags: list[TagChip]
    visible_tags: list[TagChip]
    tag_overflow: int
    tag_names: str
    due_label: str
    due_state: str
    milestone_id: int
    milestone_name: str


class IssueFormData(TypedDict):
    """Named fields submitted by the create-issue form."""

    title: str
    description: str
    status: str
    priority: str
    category: str
    assignee: str


class IssueOption(TypedDict):
    """Selectable Issue for relation and subtask dialogs."""

    id: int
    label: str
    status: str


def _format_date(value: datetime | date | None) -> str:
    if value is None:
        return ""
    # Avoid POSIX-only strftime flags such as %-d; they raise on Windows.
    return f"{value.day} {value.strftime('%b %Y')}"


def _format_datetime(value: datetime | None) -> str:
    """Human-readable timestamp for the issue detail page."""
    if value is None:
        return "—"
    hour12 = value.hour % 12 or 12
    return f"{value.day} {value.strftime('%b %Y')}, {hour12}:{value.strftime('%M %p')}"


def _issue_options(issues: list[Issue]) -> list[IssueOption]:
    return [
        {
            "id": issue.id or 0,
            "label": f"#{issue.id} — {issue.title}",
            "status": issue.status,
        }
        for issue in issues
        if issue.id is not None
    ]


def _split_relation_groups(
    rows: list[RelatedIssueRow],
) -> dict[str, list[RelatedIssueRow]]:
    grouped = {
        RELATION_DISPLAY_BLOCKS: [],
        RELATION_DISPLAY_BLOCKED_BY: [],
        RELATION_DISPLAY_RELATES_TO: [],
        RELATION_DISPLAY_DUPLICATES: [],
        RELATION_DISPLAY_DUPLICATED_BY: [],
    }
    for row in rows:
        grouped.setdefault(row["group"], []).append(row)
    return grouped


def _tag_chips(tags: list[Tag]) -> list[TagChip]:
    return [{"id": tag.id or 0, "name": tag.name} for tag in tags]


def _to_issue_row(
    issue: Issue,
    search_query: str = "",
    tags: list[Tag] | None = None,
    milestone_name: str = "",
    today: date | None = None,
) -> IssueRow:
    query = search_query.strip()
    title_prefix, title_hit, title_suffix = issue.title, "", ""
    match_excerpt = ""
    excerpt_prefix, excerpt_hit, excerpt_suffix = "", "", ""
    if query:
        title_prefix, title_hit, title_suffix = split_match(issue.title, query)
        if not title_hit:
            match_excerpt, excerpt_prefix, excerpt_hit, excerpt_suffix = (
                description_match_parts(issue.description, query)
            )
    chips = _tag_chips(tags or [])
    due_state = issue_due_state(
        issue.due_date, issue.status, issue.archived_at, today
    )
    return {
        "id": issue.id or 0,
        "title": issue.title,
        "status": issue.status,
        "priority": issue.priority,
        "category": issue.category,
        "assignee": issue.assignee or "Unassigned",
        "created_at": _format_date(issue.created_at),
        "updated_at": _format_date(issue.updated_at),
        "match_excerpt": match_excerpt,
        "title_prefix": title_prefix,
        "title_hit": title_hit,
        "title_suffix": title_suffix,
        "excerpt_prefix": excerpt_prefix,
        "excerpt_hit": excerpt_hit,
        "excerpt_suffix": excerpt_suffix,
        "is_archived": issue.archived_at is not None,
        "archived_at": _format_date(issue.archived_at),
        "tags": chips,
        "visible_tags": chips[:VISIBLE_ISSUE_TAG_CHIPS],
        "tag_overflow": max(0, len(chips) - VISIBLE_ISSUE_TAG_CHIPS),
        "tag_names": ", ".join(chip["name"] for chip in chips),
        "due_label": format_due_label(issue.due_date, due_state),
        "due_state": due_state,
        "milestone_id": issue.milestone_id or 0,
        "milestone_name": milestone_name,
    }


class AppState(rx.State):
    """Shared UI state, including issues loaded from the database."""

    issues: list[IssueRow] = []
    recent_issues: list[IssueRow] = []
    open_issues: str = "0"
    critical_issues: str = "0"
    resolved_issues: str = "0"
    resolution_rate: str = "0%"
    dashboard_critical_unresolved: int = 0
    dashboard_in_progress: int = 0
    dashboard_total_issues: int = 0
    dashboard_open_count: int = 0
    dashboard_resolved_count: int = 0
    dashboard_unresolved_priority: list[dict] = []
    dashboard_avg_resolution_hours: float | None = None
    needs_attention: list[OldestRow] = []
    dashboard_recent_activity: list[DashboardActivityRow] = []
    dashboard_created_vs_resolved: list[CreatedResolvedRow] = []
    dashboard_pulse_text: str = ""
    dashboard_oldest_unresolved_age: float | None = None
    dashboard_reopened_count: int = 0
    dashboard_overdue_count: int = 0
    dashboard_due_soon_count: int = 0
    dashboard_next_milestone_id: int = 0
    dashboard_next_milestone_name: str = ""
    dashboard_next_milestone_due: str = ""
    show_create_issue: bool = False
    form_error: str = ""
    show_edit_issue: bool = False
    edit_issue_id: int | None = None
    edit_title: str = ""
    edit_description: str = ""
    edit_status: str = DEFAULT_STATUS
    edit_priority: str = DEFAULT_PRIORITY
    edit_category: str = DEFAULT_CATEGORY
    edit_assignee: str = ""
    edit_due_date: str = ""
    edit_milestone_label: str = NO_MILESTONE_LABEL
    edit_milestone_id: int | None = None
    create_due_date: str = ""
    create_milestone_label: str = NO_MILESTONE_LABEL
    create_milestone_id: int | None = None
    milestone_select_options: list[dict] = []
    edit_form_error: str = ""
    show_delete_issue: bool = False
    delete_issue_id: int | None = None
    delete_issue_title: str = ""
    show_archive_issue: bool = False
    archive_issue_id: int | None = None
    archive_issue_title: str = ""
    search_query: str = ""
    status_filter: str = FILTER_ALL
    priority_filter: str = FILTER_ALL
    category_filter: str = FILTER_ALL
    assignee_filter: str = FILTER_ALL
    tag_filter: int | None = None
    sort_option: str = DEFAULT_SORT
    scope_filter: str = DEFAULT_SCOPE
    view: str = VIEW_TABLE
    tag_options: list[TagChip] = []
    create_tag_ids: list[int] = []
    edit_tag_ids: list[int] = []
    create_tag_draft: str = ""
    edit_tag_draft: str = ""
    create_tag_error: str = ""
    edit_tag_error: str = ""
    has_issues: bool = False
    issues_loaded: bool = False
    dashboard_loaded: bool = False
    analytics_loaded: bool = False
    is_creating_issue: bool = False
    is_saving_issue: bool = False
    is_deleting_issue: bool = False
    is_archiving_issue: bool = False
    is_restoring_issue: bool = False
    is_updating_status: bool = False
    create_form_key: int = 0
    analytics_total_issues: int = 0
    analytics_open_issues: int = 0
    analytics_in_progress_issues: int = 0
    analytics_resolved_issues: int = 0
    analytics_resolution_rate: float = 0.0
    analytics_avg_resolution_hours: float | None = None
    analytics_median_resolution_hours: float | None = None
    analytics_critical_unresolved: int = 0
    analytics_critical_unresolved_rate: float = 0.0
    analytics_reopened_issues: int = 0
    analytics_status_changes: int = 0
    priority_breakdown: list[CountRow] = []
    category_breakdown: list[CountRow] = []
    issues_over_time: list[TimeRow] = []
    created_vs_resolved: list[CreatedResolvedRow] = []
    issue_aging: list[CountRow] = []
    oldest_unresolved: list[OldestRow] = []
    resolution_by_priority: list[ResolutionPriorityRow] = []
    most_active_issues: list[ActiveIssueRow] = []
    assignee_workload: list[AssigneeRow] = []
    detail_issue_id: int | None = None
    detail_title: str = ""
    detail_description: str = ""
    detail_status: str = ""
    detail_priority: str = ""
    detail_category: str = ""
    detail_assignee: str = ""
    detail_created_at: str = ""
    detail_updated_at: str = ""
    detail_resolved_at: str = ""
    detail_archived: bool = False
    detail_archived_at: str = ""
    detail_tags: list[TagChip] = []
    detail_issue_found: bool = False
    detail_loading: bool = True
    detail_activity: list[ActivityRow] = []
    detail_insight: str = ""
    detail_parent_id: int | None = None
    detail_parent_title: str = ""
    detail_parent_archived: bool = False
    detail_subtasks: list[SubtaskRow] = []
    detail_subtask_summary: str = ""
    detail_rel_blocks: list[RelatedIssueRow] = []
    detail_rel_blocked_by: list[RelatedIssueRow] = []
    detail_rel_relates_to: list[RelatedIssueRow] = []
    detail_rel_duplicates: list[RelatedIssueRow] = []
    detail_rel_duplicated_by: list[RelatedIssueRow] = []
    detail_due_label: str = ""
    detail_due_state: str = ""
    detail_milestone_id: int = 0
    detail_milestone_name: str = ""
    detail_timeline_filter: str = TIMELINE_CATEGORY_ALL
    milestones_loaded: bool = False
    active_milestone_rows: list[dict] = []
    completed_milestone_rows: list[dict] = []
    show_create_milestone: bool = False
    show_edit_milestone: bool = False
    milestone_form_error: str = ""
    milestone_name_draft: str = ""
    milestone_description_draft: str = ""
    milestone_due_draft: str = ""
    editing_milestone_id: int | None = None
    is_saving_milestone: bool = False
    milestone_detail_found: bool = False
    milestone_detail_loading: bool = True
    milestone_detail_id: int = 0
    milestone_detail_name: str = ""
    milestone_detail_description: str = ""
    milestone_detail_due_label: str = ""
    milestone_detail_due_state: str = ""
    milestone_detail_is_completed: bool = False
    milestone_detail_completed_at: str = ""
    milestone_detail_progress: str = ""
    milestone_detail_active_issues: list[dict] = []
    milestone_detail_archived_issues: list[dict] = []
    creating_subtask: bool = False
    create_parent_issue_id: int | None = None
    show_add_relation: bool = False
    relation_type_draft: str = DEFAULT_RELATION_TYPE
    relation_target_id: int | None = None
    relation_target_label: str = RELATION_SELECT_PLACEHOLDER
    relation_candidates: list[IssueOption] = []
    relation_error: str = ""
    is_saving_relation: bool = False
    show_link_subtask: bool = False
    link_subtask_id: int | None = None
    link_subtask_label: str = RELATION_SELECT_PLACEHOLDER
    link_subtask_candidates: list[IssueOption] = []
    link_subtask_error: str = ""
    is_linking_subtask: bool = False
    show_change_parent: bool = False
    change_parent_id: int | None = None
    change_parent_label: str = RELATION_SELECT_PLACEHOLDER
    change_parent_candidates: list[IssueOption] = []
    change_parent_error: str = ""
    is_changing_parent: bool = False
    is_removing_relation: bool = False
    is_detaching_subtask: bool = False

    @rx.var
    def page_title(self) -> str:
        path = self.router.url.path
        if path == "/issues" or path.startswith("/issues/"):
            return "Issues"
        if path == "/milestones" or path.startswith("/milestones/"):
            return "Milestones"
        titles = {
            "/": "Dashboard",
            "/analytics": "Analytics",
            "/settings": "About",
        }
        return titles.get(path, "Trackr")

    @rx.var
    def issue_count_label(self) -> str:
        count = len(self.issues)
        return "1 issue" if count == 1 else f"{count} issues"

    @rx.var
    def filters_active(self) -> bool:
        return (
            self.search_query != ""
            or self.status_filter != FILTER_ALL
            or self.priority_filter != FILTER_ALL
            or self.category_filter != FILTER_ALL
            or self.assignee_filter != FILTER_ALL
            or self.tag_filter is not None
            or self.sort_option != DEFAULT_SORT
        )

    @rx.var
    def is_archived_scope(self) -> bool:
        return self.scope_filter == SCOPE_ARCHIVED

    @rx.var
    def detail_issues_href(self) -> str:
        if self.detail_archived:
            return issues_path(IssueFilters(scope_filter=SCOPE_ARCHIVED))
        return "/issues"

    @rx.var
    def relation_candidate_labels(self) -> list[str]:
        return self._option_labels(self.relation_candidates)

    @rx.var
    def link_subtask_labels(self) -> list[str]:
        return self._option_labels(self.link_subtask_candidates)

    @rx.var
    def change_parent_labels(self) -> list[str]:
        return self._option_labels(self.change_parent_candidates)

    @rx.var
    def detail_has_parent(self) -> bool:
        return self.detail_parent_id is not None

    @rx.var
    def detail_has_relations(self) -> bool:
        return (
            len(self.detail_rel_blocks) > 0
            or len(self.detail_rel_blocked_by) > 0
            or len(self.detail_rel_relates_to) > 0
            or len(self.detail_rel_duplicates) > 0
            or len(self.detail_rel_duplicated_by) > 0
        )

    @rx.var
    def active_saved_view(self) -> str:
        return saved_view_name(self._issue_filters())

    @rx.var
    def analytics_resolution_rate_label(self) -> str:
        return f"{self.analytics_resolution_rate:.1f}%"

    @rx.var
    def analytics_avg_resolution_label(self) -> str:
        hours = self.analytics_avg_resolution_hours
        if hours is None:
            return "—"
        if hours < 48:
            return f"{hours:.1f} hours"
        return f"{hours / 24:.1f} days"

    @rx.var
    def analytics_median_resolution_label(self) -> str:
        hours = self.analytics_median_resolution_hours
        if hours is None:
            return "—"
        if hours < 48:
            return f"{hours:.1f} hours"
        return f"{hours / 24:.1f} days"

    @rx.var
    def analytics_critical_unresolved_rate_label(self) -> str:
        return f"{self.analytics_critical_unresolved_rate:.1f}% of Critical"

    @rx.var
    def analytics_aging_insight(self) -> str:
        """One-line aging note from already-loaded bucket counts."""
        for row in self.issue_aging:
            if row["label"].startswith("15+") and row["count"] > 0:
                count = row["count"]
                if count == 1:
                    return "1 unresolved issue is 15+ days old."
                return f"{count} unresolved issues are 15+ days old."
        return "Currently unresolved issues by age."

    @rx.var
    def resolution_by_priority_display(self) -> list[dict]:
        """Priority rows with the same hours/days label used by Analytics KPIs."""
        rows: list[dict] = []
        for row in self.resolution_by_priority:
            hours = row["hours"]
            if hours is None:
                display = "—"
            elif hours < 48:
                display = f"{hours:.1f} hours"
            else:
                display = f"{hours / 24:.1f} days"
            rows.append({
                "label": row["label"],
                "hours": hours,
                "display": display,
            })
        return rows

    @rx.var
    def resolution_by_priority_chart(self) -> list[dict]:
        """Chart rows with numeric hours only; missing groups stay off the chart."""
        return [
            {"label": row["label"], "hours": row["hours"]}
            for row in self.resolution_by_priority
            if row["hours"] is not None
        ]

    @rx.var
    def dashboard_unresolved_count(self) -> int:
        return self.dashboard_open_count + self.dashboard_in_progress

    @rx.var
    def dashboard_pulse_state(self) -> str:
        """Workspace-health label from already-loaded Dashboard counts."""
        if self.dashboard_open_count + self.dashboard_in_progress <= 0:
            return "Workspace clear"
        if self.dashboard_critical_unresolved > 0:
            return "Needs attention"
        return "Monitoring"

    @rx.var
    def dashboard_pulse_card_class(self) -> str:
        """State-aware Pulse surface: attention, monitoring, or clear."""
        if self.dashboard_open_count + self.dashboard_in_progress <= 0:
            theme = "trackr-pulse-card-clear"
        elif self.dashboard_critical_unresolved > 0:
            theme = "trackr-pulse-card-attention"
        else:
            theme = "trackr-pulse-card-monitoring"
        return f"border px-4 py-2.5 {theme}"

    @rx.var
    def dashboard_oldest_unresolved_label(self) -> str:
        age = self.dashboard_oldest_unresolved_age
        if age is None:
            return "—"
        return f"{age}d"

    @rx.var
    def pulse_unresolved_aria(self) -> str:
        count = self.dashboard_unresolved_count
        noun = "issue" if count == 1 else "issues"
        return f"View {count} unresolved {noun}"

    @rx.var
    def pulse_critical_aria(self) -> str:
        count = self.dashboard_critical_unresolved
        noun = "issue" if count == 1 else "issues"
        return f"View {count} unresolved Critical {noun}"

    @rx.var
    def dashboard_avg_resolution_label(self) -> str:
        hours = self.dashboard_avg_resolution_hours
        if hours is None:
            return "—"
        if hours < 48:
            return f"{hours:.1f} hours"
        return f"{hours / 24:.1f} days"

    @rx.var
    def dashboard_status_mix(self) -> list[dict]:
        """Pie slices from status counts already loaded for the Dashboard."""
        return [
            {"name": "Open", "value": self.dashboard_open_count},
            {"name": "In Progress", "value": self.dashboard_in_progress},
            {"name": "Resolved", "value": self.dashboard_resolved_count},
        ]

    @rx.var
    def dashboard_critical_takeaway(self) -> str:
        """Critical share of unresolved work from already-loaded counts."""
        total_unresolved = self.dashboard_open_count + self.dashboard_in_progress
        if total_unresolved <= 0:
            return "No unresolved issues."
        noun = "issue" if total_unresolved == 1 else "issues"
        return (
            f"{self.dashboard_critical_unresolved} of {total_unresolved} "
            f"unresolved {noun} are Critical"
        )

    @rx.var
    def dashboard_momentum_lead(self) -> str:
        """Latest-month counts from the already-loaded Created vs Resolved series."""
        if not self.dashboard_created_vs_resolved:
            return ""
        row = self.dashboard_created_vs_resolved[-1]
        return (
            f"{row['period']}: {row['created']} created · "
            f"{row['resolved']} resolved · "
        )

    @rx.var
    def dashboard_momentum_net(self) -> str:
        """Net-backlog phrase for the latest trend row. No extra query."""
        if not self.dashboard_created_vs_resolved:
            return ""
        row = self.dashboard_created_vs_resolved[-1]
        net = int(row["created"]) - int(row["resolved"])
        if net > 0:
            return f"net backlog +{net}"
        if net < 0:
            return f"net backlog {net}"
        return "net backlog unchanged"

    def load_dashboard_data(self):
        """Load unfiltered operational overview data for the dashboard."""
        now = utc_now()
        with rx.session() as session:
            (
                total,
                open_count,
                in_progress_count,
                resolved_count,
                rate,
            ) = status_summary(session)
            critical_unresolved_count, _unresolved_rate = critical_unresolved(session)
            avg_hours, _median, _by_priority = resolution_from_rows(
                resolved_issue_rows(session)
            )
            recent_records = list(
                session.exec(
                    select(Issue)
                    .where(Issue.archived_at.is_(None))
                    .order_by(Issue.created_at.desc())
                    .limit(RECENT_ISSUE_LIMIT)
                ).all()
            )
            oldest_age = oldest_unresolved_age_days(session, now)
            attention = load_needs_attention(
                session, now, global_oldest_age=oldest_age
            )
            activity = recent_activity_feed(session, _format_datetime)
            trend = created_vs_resolved(session)
            reopened = reopened_issue_count(session)
            unresolved_priorities = unresolved_priority_counts(session)
            today = calendar_today()
            overdue_count, due_soon_count = dashboard_planning_counts(session, today)
            next_milestone = next_active_milestone(session)
            recent_names = {
                milestone_id: milestone.name
                for milestone_id, milestone in milestones_by_ids(
                    session,
                    [
                        issue.milestone_id
                        for issue in recent_records
                        if issue.milestone_id is not None
                    ],
                ).items()
            }

        unresolved_total = open_count + in_progress_count
        self.open_issues = str(open_count)
        self.critical_issues = str(critical_unresolved_count)
        self.resolved_issues = str(resolved_count)
        self.resolution_rate = f"{rate:.1f}%"
        self.dashboard_critical_unresolved = critical_unresolved_count
        self.dashboard_in_progress = in_progress_count
        self.dashboard_total_issues = total
        self.dashboard_open_count = open_count
        self.dashboard_resolved_count = resolved_count
        max_unresolved_priority = max(
            (row["count"] for row in unresolved_priorities),
            default=0,
        )
        self.dashboard_unresolved_priority = [
            {
                "label": row["label"],
                "count": row["count"],
                "bar_pct": (
                    round((row["count"] / max_unresolved_priority) * 100)
                    if max_unresolved_priority
                    else 0
                ),
            }
            for row in unresolved_priorities
        ]
        self.dashboard_avg_resolution_hours = avg_hours
        self.recent_issues = [
            _to_issue_row(
                issue,
                milestone_name=recent_names.get(issue.milestone_id or 0, ""),
                today=today,
            )
            for issue in recent_records
        ]
        self.needs_attention = attention
        self.dashboard_recent_activity = activity
        self.dashboard_created_vs_resolved = trend
        self.dashboard_oldest_unresolved_age = oldest_age
        self.dashboard_reopened_count = reopened
        self.dashboard_overdue_count = overdue_count
        self.dashboard_due_soon_count = due_soon_count
        if next_milestone is None or next_milestone.id is None:
            self.dashboard_next_milestone_id = 0
            self.dashboard_next_milestone_name = ""
            self.dashboard_next_milestone_due = ""
        else:
            self.dashboard_next_milestone_id = next_milestone.id
            self.dashboard_next_milestone_name = next_milestone.name
            next_state = milestone_due_state(
                next_milestone.due_date, next_milestone.completed_at, today
            )
            self.dashboard_next_milestone_due = format_due_label(
                next_milestone.due_date, next_state
            )
        self.dashboard_pulse_text = pulse_text(
            total,
            unresolved_total,
            critical_unresolved_count,
            oldest_age,
            reopened,
        )
        self.has_issues = total > 0
        self.dashboard_loaded = True

    def load_issues(self):
        """Load filtered and sorted issues for the Issues table."""
        with rx.session() as session:
            existing_id = session.exec(
                scope_exists_statement(self.scope_filter)
            ).first()
            statement = filtered_issue_statement(
                self.search_query,
                self.status_filter,
                self.priority_filter,
                self.category_filter,
                self.assignee_filter,
                self.tag_filter,
                self.sort_option,
                self.scope_filter,
            )
            records = list(session.exec(statement).all())
            issue_ids = [issue.id for issue in records if issue.id is not None]
            tags_map = tags_by_issue_ids(session, issue_ids)
            self.tag_options = _tag_chips(list_tags(session))
            milestone_names = {
                milestone_id: milestone.name
                for milestone_id, milestone in milestones_by_ids(
                    session,
                    [
                        issue.milestone_id
                        for issue in records
                        if issue.milestone_id is not None
                    ],
                ).items()
            }
            today = calendar_today()

        self.has_issues = existing_id is not None
        self.issues = [
            _to_issue_row(
                issue,
                self.search_query,
                tags_map.get(issue.id or 0, []),
                milestone_names.get(issue.milestone_id or 0, ""),
                today,
            )
            for issue in records
        ]
        self.issues_loaded = True

    def _on_issue_detail_page(self) -> bool:
        return self.router.route_id == ISSUE_DETAIL_ROUTE

    def _clear_issue_detail(self):
        self.detail_issue_id = None
        self.detail_title = ""
        self.detail_description = ""
        self.detail_status = ""
        self.detail_priority = ""
        self.detail_category = ""
        self.detail_assignee = ""
        self.detail_created_at = ""
        self.detail_updated_at = ""
        self.detail_resolved_at = ""
        self.detail_archived = False
        self.detail_archived_at = ""
        self.detail_tags = []
        self.detail_issue_found = False
        self.detail_loading = False
        self.detail_activity = []
        self.detail_insight = ""
        self.detail_parent_id = None
        self.detail_parent_title = ""
        self.detail_parent_archived = False
        self.detail_subtasks = []
        self.detail_subtask_summary = ""
        self.detail_rel_blocks = []
        self.detail_rel_blocked_by = []
        self.detail_rel_relates_to = []
        self.detail_rel_duplicates = []
        self.detail_rel_duplicated_by = []
        self.detail_due_label = ""
        self.detail_due_state = ""
        self.detail_milestone_id = 0
        self.detail_milestone_name = ""
        self.detail_timeline_filter = TIMELINE_CATEGORY_ALL

    def load_issue_detail(self):
        """Load one issue from the database using the dynamic route id."""
        self._load_issue_detail(show_loading=True)

    def _load_issue_detail(self, show_loading: bool = True):
        """Load detail state. Initial page load may show a spinner; refreshes do not."""
        if show_loading:
            self.detail_loading = True
            self.detail_issue_found = False
        raw = str(self.issue_id or "")
        try:
            issue_pk = int(raw)
        except (TypeError, ValueError):
            self._clear_issue_detail()
            return

        with rx.session() as session:
            issue = session.get(Issue, issue_pk)
            if issue is None:
                self._clear_issue_detail()
                return
            records = list(
                session.exec(
                    select(IssueActivity)
                    .where(IssueActivity.issue_id == issue_pk)
                    .order_by(
                        IssueActivity.created_at.desc(),
                        IssueActivity.id.desc(),
                    )
                ).all()
            )
            self.detail_issue_id = issue.id
            self.detail_title = issue.title
            self.detail_description = issue.description
            self.detail_status = issue.status
            self.detail_priority = issue.priority
            self.detail_category = issue.category
            self.detail_assignee = issue.assignee or "Unassigned"
            self.detail_created_at = _format_datetime(issue.created_at)
            self.detail_updated_at = _format_datetime(issue.updated_at)
            self.detail_resolved_at = _format_datetime(issue.resolved_at)
            self.detail_archived = issue.archived_at is not None
            self.detail_archived_at = _format_date(issue.archived_at)
            detail_tags = []
            if issue.id is not None:
                detail_tags = tags_by_issue_ids(session, [issue.id]).get(issue.id, [])
            self.detail_tags = _tag_chips(detail_tags)
            self.tag_options = _tag_chips(list_tags(session))
            self.detail_activity = [
                to_activity_row(row, _format_datetime) for row in records
            ]
            self.detail_timeline_filter = TIMELINE_CATEGORY_ALL
            today = calendar_today()
            due_state = issue_due_state(
                issue.due_date, issue.status, issue.archived_at, today
            )
            self.detail_due_label = format_due_label(issue.due_date, due_state)
            self.detail_due_state = due_state
            if issue.milestone_id is None:
                self.detail_milestone_id = 0
                self.detail_milestone_name = ""
            else:
                milestone = session.get(Milestone, issue.milestone_id)
                self.detail_milestone_id = issue.milestone_id
                self.detail_milestone_name = (
                    milestone.name if milestone is not None else ""
                )
            self.detail_insight = issue_insight_text(issue, records, utc_now())
            parent_row = parent_for_issue(session, issue)
            if parent_row is None:
                self.detail_parent_id = None
                self.detail_parent_title = ""
                self.detail_parent_archived = False
            else:
                self.detail_parent_id = parent_row["id"]
                self.detail_parent_title = parent_row["title"]
                self.detail_parent_archived = parent_row["is_archived"]
            if issue.id is not None:
                children = subtasks_for_issue(session, issue.id)
            else:
                children = []
            self.detail_subtasks = children
            self.detail_subtask_summary = subtask_progress(children)["summary"]
            grouped = _split_relation_groups(
                relations_for_issue(session, issue_pk)
            )
            self.detail_rel_blocks = grouped[RELATION_DISPLAY_BLOCKS]
            self.detail_rel_blocked_by = grouped[RELATION_DISPLAY_BLOCKED_BY]
            self.detail_rel_relates_to = grouped[RELATION_DISPLAY_RELATES_TO]
            self.detail_rel_duplicates = grouped[RELATION_DISPLAY_DUPLICATES]
            self.detail_rel_duplicated_by = grouped[RELATION_DISPLAY_DUPLICATED_BY]
            self.detail_issue_found = True
            self.detail_loading = False

    def _reload_detail_quietly(self):
        """Refresh the open detail page without a full-page loading spinner."""
        if self._on_issue_detail_page():
            self._load_issue_detail(show_loading=False)

    def load_analytics_data(self):
        """Load unfiltered analytics for the full Issue table."""
        now = utc_now()
        with rx.session() as session:
            (
                total,
                open_count,
                in_progress_count,
                resolved_count,
                rate,
            ) = status_summary(session)
            resolved_rows = resolved_issue_rows(session)
            avg_hours, median_hours, by_priority = resolution_from_rows(resolved_rows)
            unresolved_count, unresolved_rate = critical_unresolved(session)
            unresolved_rows = unresolved_issue_rows(session)
            aging, oldest = aging_and_oldest(unresolved_rows, now)
            created_resolved = created_vs_resolved(session)
            priorities = priority_breakdown(session)
            categories = category_breakdown(session)
            workload = assignee_workload(session)
            reopened = reopened_issue_count(session)
            status_changes = status_change_count(session)
            active_issues = load_most_active_issues(session)

        self.analytics_total_issues = total
        self.analytics_open_issues = open_count
        self.analytics_in_progress_issues = in_progress_count
        self.analytics_resolved_issues = resolved_count
        self.analytics_resolution_rate = rate
        self.analytics_avg_resolution_hours = avg_hours
        self.analytics_median_resolution_hours = median_hours
        self.analytics_critical_unresolved = unresolved_count
        self.analytics_critical_unresolved_rate = unresolved_rate
        self.analytics_reopened_issues = reopened
        self.analytics_status_changes = status_changes
        self.priority_breakdown = priorities
        self.category_breakdown = categories
        self.created_vs_resolved = created_resolved
        self.issue_aging = aging
        self.oldest_unresolved = oldest
        self.resolution_by_priority = by_priority
        self.most_active_issues = active_issues
        max_active = max((row["count"] for row in workload), default=0)
        self.assignee_workload = [
            {
                "assignee": row["assignee"],
                "count": row["count"],
                "bar_pct": (
                    round((row["count"] / max_active) * 100) if max_active else 0
                ),
            }
            for row in workload
        ]
        self.analytics_loaded = True

    @rx.var
    def board_open_issues(self) -> list[IssueRow]:
        return self._board_rows_for("Open")

    @rx.var
    def board_in_progress_issues(self) -> list[IssueRow]:
        return self._board_rows_for("In Progress")

    @rx.var
    def board_resolved_issues(self) -> list[IssueRow]:
        return self._board_rows_for("Resolved")

    @rx.var
    def show_board_open(self) -> bool:
        return "Open" in visible_board_columns(self.status_filter)

    @rx.var
    def show_board_in_progress(self) -> bool:
        return "In Progress" in visible_board_columns(self.status_filter)

    @rx.var
    def show_board_resolved(self) -> bool:
        return "Resolved" in visible_board_columns(self.status_filter)

    @rx.var
    def detail_timeline_items(self) -> list[dict]:
        rows = filter_activity_rows(
            self.detail_activity, self.detail_timeline_filter
        )
        return flatten_timeline_groups(group_activity_rows(rows))

    @rx.var
    def detail_timeline_empty_text(self) -> str:
        return timeline_empty_text(self.detail_timeline_filter)

    @rx.var
    def milestone_option_labels(self) -> list[str]:
        return [NO_MILESTONE_LABEL] + [
            str(item.get("label") or "") for item in self.milestone_select_options
        ]

    @rx.var
    def create_milestone_labels(self) -> list[str]:
        return self.milestone_option_labels

    @rx.var
    def edit_milestone_labels(self) -> list[str]:
        return self.milestone_option_labels

    @rx.var
    def tag_filter_items(self) -> list[str]:
        names = [FILTER_ALL]
        names.extend(tag["name"] for tag in self.tag_options)
        if self.tag_filter is not None:
            known = {tag["id"] for tag in self.tag_options}
            if self.tag_filter not in known:
                names.append(UNKNOWN_TAG_LABEL)
        return names

    @rx.var
    def tag_filter_value(self) -> str:
        if self.tag_filter is None:
            return FILTER_ALL
        for tag in self.tag_options:
            if tag["id"] == self.tag_filter:
                return tag["name"]
        return UNKNOWN_TAG_LABEL

    @rx.var
    def create_selected_tags(self) -> list[TagChip]:
        return self._chips_for_ids(self.create_tag_ids)

    @rx.var
    def edit_selected_tags(self) -> list[TagChip]:
        return self._chips_for_ids(self.edit_tag_ids)

    @rx.var
    def create_tag_select_items(self) -> list[str]:
        return self._available_tag_names(self.create_tag_ids)

    @rx.var
    def edit_tag_select_items(self) -> list[str]:
        return self._available_tag_names(self.edit_tag_ids)

    @rx.var
    def create_tag_select_value(self) -> str:
        return TAG_SELECT_PLACEHOLDER

    @rx.var
    def edit_tag_select_value(self) -> str:
        return TAG_SELECT_PLACEHOLDER

    @rx.var
    def create_tags_at_limit(self) -> bool:
        return len(self.create_tag_ids) >= MAX_TAGS_PER_ISSUE

    @rx.var
    def edit_tags_at_limit(self) -> bool:
        return len(self.edit_tag_ids) >= MAX_TAGS_PER_ISSUE

    def _chips_for_ids(self, tag_ids: list[int]) -> list[TagChip]:
        by_id = {tag["id"]: tag for tag in self.tag_options}
        return [by_id[tag_id] for tag_id in tag_ids if tag_id in by_id]

    def _available_tag_names(self, selected_ids: list[int]) -> list[str]:
        selected = set(selected_ids)
        names = [
            tag["name"] for tag in self.tag_options if tag["id"] not in selected
        ]
        return [TAG_SELECT_PLACEHOLDER, *names]

    def _upsert_tag_option(self, tag: Tag) -> None:
        chip: TagChip = {"id": tag.id or 0, "name": tag.name}
        options = [item for item in self.tag_options if item["id"] != chip["id"]]
        options.append(chip)
        options.sort(key=lambda item: item["name"].casefold())
        self.tag_options = options

    def _refresh_tag_options(self) -> None:
        with rx.session() as session:
            self.tag_options = _tag_chips(list_tags(session))

    def _resolve_tag_from_name(self, raw: str) -> tuple[Tag | None, str | None]:
        with rx.session() as session:
            result = create_or_get_tag(session, raw)
            if result.status == "invalid" or result.tag is None:
                return None, result.error or "Tag name is invalid."
            session.commit()
            session.refresh(result.tag)
            tag_id = result.tag.id
            tag_name = result.tag.name
            tag_normalized = result.tag.normalized_name
        if tag_id is None:
            return None, "Tag name is invalid."
        tag = Tag(id=tag_id, name=tag_name, normalized_name=tag_normalized)
        self._upsert_tag_option(tag)
        return tag, None

    def _select_tag_id(self, current: list[int], tag_id: int) -> tuple[list[int], str]:
        if tag_id in current:
            return current, ""
        if len(current) >= MAX_TAGS_PER_ISSUE:
            return current, f"An issue can have at most {MAX_TAGS_PER_ISSUE} tags."
        return [*current, tag_id], ""

    def _board_rows_for(self, status: str) -> list[IssueRow]:
        groups = partition_issue_rows(
            self.issues, visible_board_columns(self.status_filter)
        )
        return list(groups.get(status, []))

    def _issue_filters(self) -> IssueFilters:
        return IssueFilters(
            search_query=self.search_query,
            status_filter=self.status_filter,
            priority_filter=self.priority_filter,
            category_filter=self.category_filter,
            assignee_filter=self.assignee_filter,
            tag_filter=self.tag_filter,
            sort_option=self.sort_option,
            scope_filter=self.scope_filter,
            view=self.view,
        )

    def _apply_filter_fields(self, filters: IssueFilters) -> None:
        self.search_query = filters.search_query
        self.status_filter = filters.status_filter
        self.priority_filter = filters.priority_filter
        self.category_filter = filters.category_filter
        self.assignee_filter = filters.assignee_filter
        self.tag_filter = filters.tag_filter
        self.sort_option = filters.sort_option
        self.scope_filter = filters.scope_filter
        self.view = filters.view

    def _router_issue_filters(self) -> IssueFilters:
        return parse_issue_params(dict(self.router.url.query_parameters))

    def _navigate_issue_filters(self, filters: IssueFilters, *, replace: bool):
        """Keep controlled inputs in sync; load only when the URL already matches.

        Local fields are written so selects/search do not snap back while
        react-router navigates. The Issues query runs once: here if the URL is
        already canonical, otherwise in sync_issues_from_url after redirect.
        """
        self._apply_filter_fields(filters)
        if (
            self.router.url.path == "/issues"
            and self._router_issue_filters() == filters
        ):
            self.load_issues()
            return
        return rx.redirect(issues_path(filters), replace=replace)

    def sync_issues_from_url(self):
        """Hydrate Issues filters from the URL. Does not redirect."""
        self._apply_filter_fields(self._router_issue_filters())
        self.load_issues()

    def set_search_query(self, value: str):
        return self._navigate_issue_filters(
            self._issue_filters().with_updates(search_query=value.strip()),
            replace=True,
        )

    def clear_search_query(self):
        return self._navigate_issue_filters(
            self._issue_filters().with_updates(search_query=""),
            replace=True,
        )

    def set_status_filter(self, value: str):
        return self._navigate_issue_filters(
            self._issue_filters().with_updates(status_filter=value),
            replace=False,
        )

    def set_priority_filter(self, value: str):
        return self._navigate_issue_filters(
            self._issue_filters().with_updates(priority_filter=value),
            replace=False,
        )

    def set_category_filter(self, value: str):
        return self._navigate_issue_filters(
            self._issue_filters().with_updates(category_filter=value),
            replace=False,
        )

    def set_assignee_filter(self, value: str):
        return self._navigate_issue_filters(
            self._issue_filters().with_updates(assignee_filter=value),
            replace=False,
        )

    def set_tag_filter(self, value: str):
        if value == UNKNOWN_TAG_LABEL:
            return
        tag_id = None
        if value != FILTER_ALL:
            for tag in self.tag_options:
                if tag["name"] == value:
                    tag_id = tag["id"]
                    break
        return self._navigate_issue_filters(
            self._issue_filters().with_updates(tag_filter=tag_id),
            replace=False,
        )

    def set_sort_option(self, value: str):
        return self._navigate_issue_filters(
            self._issue_filters().with_updates(sort_option=value),
            replace=False,
        )

    def set_issues_view(self, value: str):
        return self._navigate_issue_filters(
            self._issue_filters().with_updates(view=value),
            replace=False,
        )

    def apply_saved_view(self, name: str):
        """Navigate to a named preset while keeping Table or Board."""
        preset = filters_from_saved_view(name, view=self.view)
        if preset is None:
            return
        return self._navigate_issue_filters(preset, replace=False)

    def export_issues_csv(self):
        """Download the current filtered Issue rows as CSV."""
        with rx.session() as session:
            records = list(
                session.exec(
                    filtered_issue_statement(
                        self.search_query,
                        self.status_filter,
                        self.priority_filter,
                        self.category_filter,
                        self.assignee_filter,
                        self.tag_filter,
                        self.sort_option,
                        self.scope_filter,
                    )
                ).all()
            )
            issue_ids = [issue.id for issue in records if issue.id is not None]
            tags_map = tags_by_issue_ids(session, issue_ids)
            milestone_names = {
                milestone_id: milestone.name
                for milestone_id, milestone in milestones_by_ids(
                    session,
                    [
                        issue.milestone_id
                        for issue in records
                        if issue.milestone_id is not None
                    ],
                ).items()
            }
        if not records:
            return
        filename = f"trackr_issues_{utc_now().strftime('%Y-%m-%d')}.csv"
        return rx.download(
            data=issues_csv(records, tags_map, milestone_names),
            filename=filename,
            mime_type="text/csv",
        )

    def clear_filters(self):
        """Reset filters and sort; keep Table or Board."""
        return self._navigate_issue_filters(
            cleared_issue_filters(self._issue_filters()),
            replace=False,
        )

    def _open_create_dialog(self):
        """Open a fresh create dialog, remounting the form only on this open."""
        if not self.show_create_issue:
            self.create_form_key += 1
        self.form_error = ""
        self.create_tag_ids = []
        self.create_tag_draft = ""
        self.create_tag_error = ""
        self.create_due_date = ""
        self.create_milestone_label = NO_MILESTONE_LABEL
        self.create_milestone_id = None
        self._refresh_tag_options()
        self._refresh_milestone_options()
        self.show_create_issue = True

    def open_create_issue(self):
        """Open the create-issue dialog."""
        self.creating_subtask = False
        self.create_parent_issue_id = None
        self._open_create_dialog()

    def open_create_subtask(self):
        """Open create-issue as a subtask of the current Detail issue."""
        if self.detail_issue_id is None or self.detail_archived:
            return
        if self.detail_parent_id is not None:
            return
        self.creating_subtask = True
        self.create_parent_issue_id = self.detail_issue_id
        self._open_create_dialog()

    def close_create_issue(self):
        """Close the create-issue dialog."""
        self.form_error = ""
        self.create_tag_error = ""
        self.show_create_issue = False
        self.creating_subtask = False
        self.create_parent_issue_id = None

    def set_create_issue_open(self, is_open: bool):
        """Keep dialog state in sync with Escape and outside clicks."""
        if is_open:
            self._open_create_dialog()
            return
        self.show_create_issue = False
        self.form_error = ""
        self.create_tag_error = ""
        self.creating_subtask = False
        self.create_parent_issue_id = None

    def set_create_tag_draft(self, value: str):
        self.create_tag_draft = value
        self.create_tag_error = ""

    def set_edit_tag_draft(self, value: str):
        self.edit_tag_draft = value
        self.edit_tag_error = ""

    def remove_create_tag(self, tag_id: int):
        self.create_tag_ids = [item for item in self.create_tag_ids if item != tag_id]
        self.create_tag_error = ""

    def remove_edit_tag(self, tag_id: int):
        self.edit_tag_ids = [item for item in self.edit_tag_ids if item != tag_id]
        self.edit_tag_error = ""

    def select_create_tag_name(self, name: str):
        if name in ("", TAG_SELECT_PLACEHOLDER):
            return
        for tag in self.tag_options:
            if tag["name"] == name:
                selected, error = self._select_tag_id(self.create_tag_ids, tag["id"])
                self.create_tag_ids = selected
                self.create_tag_error = error
                return

    def select_edit_tag_name(self, name: str):
        if name in ("", TAG_SELECT_PLACEHOLDER):
            return
        for tag in self.tag_options:
            if tag["name"] == name:
                selected, error = self._select_tag_id(self.edit_tag_ids, tag["id"])
                self.edit_tag_ids = selected
                self.edit_tag_error = error
                return

    def add_create_tag_from_draft(self):
        tag, error = self._resolve_tag_from_name(self.create_tag_draft)
        if error or tag is None or tag.id is None:
            self.create_tag_error = error or "Tag name is invalid."
            return
        selected, limit_error = self._select_tag_id(self.create_tag_ids, tag.id)
        self.create_tag_ids = selected
        self.create_tag_error = limit_error
        self.create_tag_draft = ""

    def add_edit_tag_from_draft(self):
        tag, error = self._resolve_tag_from_name(self.edit_tag_draft)
        if error or tag is None or tag.id is None:
            self.edit_tag_error = error or "Tag name is invalid."
            return
        selected, limit_error = self._select_tag_id(self.edit_tag_ids, tag.id)
        self.edit_tag_ids = selected
        self.edit_tag_error = limit_error
        self.edit_tag_draft = ""

    def create_issue(self, form_data: IssueFormData):
        """Validate form data, insert a new Issue, and reload the list."""
        if self.is_creating_issue:
            return
        if self.create_tag_draft.strip():
            self.add_create_tag_from_draft()
            if self.create_tag_error:
                return
        error, cleaned = validate_issue_form(form_data)
        if error or cleaned is None:
            self.form_error = error or "Unable to create issue."
            return
        try:
            self._parse_due_date(self.create_due_date)
        except ValueError:
            self.form_error = "Due date is invalid."
            return

        self.is_creating_issue = True
        yield
        try:
            with rx.session() as session:
                try:
                    result = persist_new_issue(
                        session,
                        cleaned,
                        tag_ids=self.create_tag_ids,
                        parent_issue_id=self.create_parent_issue_id,
                        due_date=self._parse_due_date(self.create_due_date),
                        milestone_id=self.create_milestone_id,
                    )
                    if result.status == "invalid":
                        session.rollback()
                        self.form_error = result.error or "Unable to create issue."
                        return
                    session.commit()
                except Exception:
                    session.rollback()
                    logger.exception("Failed to create issue")
                    return rx.toast.error("Unable to create issue.")

            self.form_error = ""
            self.create_tag_ids = []
            self.create_tag_draft = ""
            self.create_tag_error = ""
            self.create_due_date = ""
            self.create_milestone_label = NO_MILESTONE_LABEL
            self.create_milestone_id = None
            self.show_create_issue = False
            created_subtask = self.creating_subtask
            self.creating_subtask = False
            self.create_parent_issue_id = None
            if created_subtask:
                self._reload_detail_quietly()
                return rx.toast.success("Subtask added.")
            if self.scope_filter == SCOPE_ARCHIVED:
                return [
                    rx.toast.success("Issue created."),
                    rx.redirect("/issues"),
                ]
            self.load_issues()
            return rx.toast.success("Issue created.")
        finally:
            self.is_creating_issue = False

    def _option_labels(self, options: list[IssueOption]) -> list[str]:
        return [RELATION_SELECT_PLACEHOLDER] + [item["label"] for item in options]

    def _id_for_label(
        self, options: list[IssueOption], label: str
    ) -> int | None:
        if label in ("", RELATION_SELECT_PLACEHOLDER):
            return None
        for item in options:
            if item["label"] == label:
                return item["id"]
        return None

    def open_add_relation(self):
        if self.detail_issue_id is None or self.detail_archived:
            return
        with rx.session() as session:
            candidates = _issue_options(
                relation_target_candidates(session, self.detail_issue_id)
            )
        self.relation_candidates = candidates
        self.relation_type_draft = DEFAULT_RELATION_TYPE
        self.relation_target_id = None
        self.relation_target_label = RELATION_SELECT_PLACEHOLDER
        self.relation_error = ""
        self.show_add_relation = True

    def close_add_relation(self):
        self.show_add_relation = False
        self.relation_error = ""

    def set_add_relation_open(self, is_open: bool):
        if is_open:
            self.open_add_relation()
            return
        self.show_add_relation = False
        self.relation_error = ""

    def set_relation_type_draft(self, value: str):
        self.relation_type_draft = value
        self.relation_error = ""

    def set_relation_target_label(self, label: str):
        self.relation_target_label = label
        self.relation_target_id = self._id_for_label(self.relation_candidates, label)
        self.relation_error = ""

    def save_relation(self):
        if self.is_saving_relation:
            return
        if self.detail_issue_id is None:
            return rx.toast.error("That issue no longer exists.")
        if self.relation_target_id is None:
            self.relation_error = "Select an issue."
            return
        self.is_saving_relation = True
        yield
        try:
            with rx.session() as session:
                try:
                    result = persist_create_relation(
                        session,
                        self.detail_issue_id,
                        self.relation_target_id,
                        self.relation_type_draft,
                    )
                    if result.status == "created":
                        session.commit()
                    elif result.status == "unchanged":
                        session.rollback()
                    else:
                        session.rollback()
                except Exception:
                    session.rollback()
                    logger.exception("Failed to create relation")
                    return rx.toast.error("Unable to add relation.")
            if result.status == "missing":
                self.relation_error = "That issue no longer exists."
                return
            if result.status == "invalid_state":
                self.relation_error = "Archived issues cannot be related."
                return
            if result.status == "invalid":
                self.relation_error = result.error or "Unable to add relation."
                return
            self.show_add_relation = False
            self._reload_detail_quietly()
            if result.status == "unchanged":
                return rx.toast.success("Relation added.")
            return rx.toast.success("Relation added.")
        finally:
            self.is_saving_relation = False

    def remove_relation(self, relation_id: int):
        if self.is_removing_relation or self.detail_archived:
            return
        self.is_removing_relation = True
        yield
        try:
            with rx.session() as session:
                try:
                    result = persist_remove_relation(session, relation_id)
                    if result.status == "removed":
                        session.commit()
                    else:
                        session.rollback()
                except Exception:
                    session.rollback()
                    logger.exception("Failed to remove relation")
                    return rx.toast.error("Unable to remove relation.")
            self._reload_detail_quietly()
            if result.status == "missing":
                return rx.toast.error("That relation no longer exists.")
            if result.status == "invalid_state":
                return rx.toast.error("Archived issues cannot be related.")
            return rx.toast.success("Relation removed.")
        finally:
            self.is_removing_relation = False

    def open_link_subtask(self):
        if self.detail_issue_id is None or self.detail_archived:
            return
        if self.detail_parent_id is not None:
            return
        with rx.session() as session:
            candidates = _issue_options(
                subtask_link_candidates(session, self.detail_issue_id)
            )
        self.link_subtask_candidates = candidates
        self.link_subtask_id = None
        self.link_subtask_label = RELATION_SELECT_PLACEHOLDER
        self.link_subtask_error = ""
        self.show_link_subtask = True

    def close_link_subtask(self):
        self.show_link_subtask = False
        self.link_subtask_error = ""

    def set_link_subtask_open(self, is_open: bool):
        if is_open:
            self.open_link_subtask()
            return
        self.show_link_subtask = False
        self.link_subtask_error = ""

    def set_link_subtask_label(self, label: str):
        self.link_subtask_label = label
        self.link_subtask_id = self._id_for_label(self.link_subtask_candidates, label)
        self.link_subtask_error = ""

    def save_link_subtask(self):
        if self.is_linking_subtask:
            return
        if self.detail_issue_id is None:
            return rx.toast.error("That issue no longer exists.")
        if self.link_subtask_id is None:
            self.link_subtask_error = "Select an issue."
            return
        self.is_linking_subtask = True
        yield
        try:
            with rx.session() as session:
                try:
                    result = persist_set_parent(
                        session, self.link_subtask_id, self.detail_issue_id
                    )
                    if result.status == "updated":
                        session.commit()
                    else:
                        session.rollback()
                except Exception:
                    session.rollback()
                    logger.exception("Failed to link subtask")
                    return rx.toast.error("Unable to add subtask.")
            if result.status == "missing":
                self.link_subtask_error = "That issue no longer exists."
                return
            if result.status == "invalid_state":
                self.link_subtask_error = "Archived issues cannot be linked."
                return
            if result.status == "invalid":
                self.link_subtask_error = result.error or "Unable to add subtask."
                return
            if result.status == "unchanged":
                self.show_link_subtask = False
                self._reload_detail_quietly()
                return rx.toast.success("Subtask added.")
            self.show_link_subtask = False
            self._reload_detail_quietly()
            return rx.toast.success("Subtask added.")
        finally:
            self.is_linking_subtask = False

    def detach_subtask(self, child_id: int):
        if self.is_detaching_subtask or self.detail_archived:
            return
        self.is_detaching_subtask = True
        yield
        try:
            with rx.session() as session:
                try:
                    result = persist_set_parent(session, child_id, None)
                    if result.status == "updated":
                        session.commit()
                    else:
                        session.rollback()
                except Exception:
                    session.rollback()
                    logger.exception("Failed to detach subtask")
                    return rx.toast.error("Unable to remove subtask.")
            self._reload_detail_quietly()
            if result.status == "missing":
                return rx.toast.error("That issue no longer exists.")
            if result.status == "invalid_state":
                return rx.toast.error("Archived issues cannot be changed.")
            return rx.toast.success("Subtask removed.")
        finally:
            self.is_detaching_subtask = False

    def remove_from_parent(self):
        if self.detail_issue_id is None:
            return
        return self.detach_subtask(self.detail_issue_id)

    def open_change_parent(self):
        if self.detail_issue_id is None or self.detail_archived:
            return
        if self.detail_parent_id is None:
            return
        with rx.session() as session:
            candidates = _issue_options(
                parent_change_candidates(session, self.detail_issue_id)
            )
        self.change_parent_candidates = candidates
        self.change_parent_id = None
        self.change_parent_label = RELATION_SELECT_PLACEHOLDER
        self.change_parent_error = ""
        self.show_change_parent = True

    def close_change_parent(self):
        self.show_change_parent = False
        self.change_parent_error = ""

    def set_change_parent_open(self, is_open: bool):
        if is_open:
            self.open_change_parent()
            return
        self.show_change_parent = False
        self.change_parent_error = ""

    def set_change_parent_label(self, label: str):
        self.change_parent_label = label
        self.change_parent_id = self._id_for_label(
            self.change_parent_candidates, label
        )
        self.change_parent_error = ""

    def save_change_parent(self):
        if self.is_changing_parent:
            return
        if self.detail_issue_id is None:
            return rx.toast.error("That issue no longer exists.")
        if self.change_parent_id is None:
            self.change_parent_error = "Select a parent issue."
            return
        self.is_changing_parent = True
        yield
        try:
            with rx.session() as session:
                try:
                    result = persist_set_parent(
                        session, self.detail_issue_id, self.change_parent_id
                    )
                    if result.status == "updated":
                        session.commit()
                    else:
                        session.rollback()
                except Exception:
                    session.rollback()
                    logger.exception("Failed to change parent")
                    return rx.toast.error("Unable to change parent.")
            if result.status == "missing":
                self.change_parent_error = "That issue no longer exists."
                return
            if result.status == "invalid_state":
                self.change_parent_error = "Archived issues cannot be changed."
                return
            if result.status == "invalid":
                self.change_parent_error = result.error or "Unable to change parent."
                return
            self.show_change_parent = False
            self._reload_detail_quietly()
            return rx.toast.success("Parent changed.")
        finally:
            self.is_changing_parent = False

    def open_edit_issue(self, issue_id: int | None):
        """Load an issue from the database into the edit dialog."""
        if issue_id is None:
            return
        with rx.session() as session:
            issue = session.get(Issue, issue_id)
            if issue is None:
                return rx.toast.error("That issue no longer exists.")
            if issue.archived_at is not None:
                return rx.toast.error("Archived issues cannot be edited.")
            tags = []
            if issue.id is not None:
                tags = tags_by_issue_ids(session, [issue.id]).get(issue.id, [])
            self.tag_options = _tag_chips(list_tags(session))
            current_options = load_milestone_options(session)
            if issue.milestone_id is not None:
                current = session.get(Milestone, issue.milestone_id)
                if current is not None and current.completed_at is not None:
                    current_options = current_options + [completed_option(current)]
            self.milestone_select_options = current_options

        self.edit_issue_id = issue.id
        self.edit_title = issue.title
        self.edit_description = issue.description
        self.edit_status = issue.status
        self.edit_priority = issue.priority
        self.edit_category = issue.category
        self.edit_assignee = issue.assignee or ""
        self.edit_due_date = issue.due_date.isoformat() if issue.due_date else ""
        if issue.milestone_id is None:
            self.edit_milestone_id = None
            self.edit_milestone_label = NO_MILESTONE_LABEL
        else:
            self.edit_milestone_id = issue.milestone_id
            self.edit_milestone_label = self._milestone_label_for_id(issue.milestone_id)
        self.edit_tag_ids = [tag.id for tag in tags if tag.id is not None]
        self.edit_tag_draft = ""
        self.edit_tag_error = ""
        self.edit_form_error = ""
        self.show_edit_issue = True

    def close_edit_issue(self):
        """Close the edit-issue dialog."""
        self.edit_form_error = ""
        self.show_edit_issue = False

    def set_edit_issue_open(self, is_open: bool):
        """Keep the edit dialog in sync with Escape and outside clicks."""
        self.show_edit_issue = is_open
        if not is_open:
            self.edit_form_error = ""

    def set_edit_title(self, value: str):
        self.edit_title = value

    def set_edit_description(self, value: str):
        self.edit_description = value

    def set_edit_status(self, value: str):
        self.edit_status = value

    def set_edit_priority(self, value: str):
        self.edit_priority = value

    def set_edit_category(self, value: str):
        self.edit_category = value

    def set_edit_assignee(self, value: str):
        self.edit_assignee = value

    def set_create_due_date(self, value: str):
        self.create_due_date = value
        self.form_error = ""

    def set_edit_due_date(self, value: str):
        self.edit_due_date = value
        self.edit_form_error = ""

    def set_create_milestone_label(self, label: str):
        self.create_milestone_label = label
        self.create_milestone_id = self._milestone_id_for_label(label)
        self.form_error = ""

    def set_edit_milestone_label(self, label: str):
        self.edit_milestone_label = label
        self.edit_milestone_id = self._milestone_id_for_label(label)
        self.edit_form_error = ""

    def set_detail_timeline_filter(self, category: str):
        if category in TIMELINE_CATEGORIES:
            self.detail_timeline_filter = category

    def save_issue(self):
        """Validate edit fields, update the Issue row, and reload the list."""
        if self.is_saving_issue:
            return
        if self.edit_tag_draft.strip():
            self.add_edit_tag_from_draft()
            if self.edit_tag_error:
                return
        form_data: IssueFormData = {
            "title": self.edit_title,
            "description": self.edit_description,
            "status": self.edit_status,
            "priority": self.edit_priority,
            "category": self.edit_category,
            "assignee": self.edit_assignee,
        }
        error, cleaned = validate_issue_form(form_data)
        if error or cleaned is None:
            self.edit_form_error = error or "Unable to save changes."
            return
        try:
            due_date = self._parse_due_date(self.edit_due_date)
        except ValueError:
            self.edit_form_error = "Due date is invalid."
            return

        if self.edit_issue_id is None:
            self.show_edit_issue = False
            return rx.toast.error("That issue no longer exists.")

        self.is_saving_issue = True
        yield
        try:
            clock = utc_now()
            with rx.session() as session:
                try:
                    result = persist_update_issue(
                        session, self.edit_issue_id, cleaned, now=clock
                    )
                    if result.status == "invalid":
                        session.rollback()
                        self.edit_form_error = result.error or "Unable to save changes."
                        return
                    if result.status in ("missing", "invalid_state"):
                        pass
                    else:
                        planning = persist_set_planning(
                            session,
                            self.edit_issue_id,
                            due_date=due_date,
                            milestone_id=self.edit_milestone_id,
                            now=clock,
                        )
                        if planning.status == "invalid":
                            session.rollback()
                            self.edit_form_error = (
                                planning.error or "Unable to save changes."
                            )
                            return
                        if planning.status == "invalid_state":
                            result = result.__class__(
                                status="invalid_state", issue=planning.issue
                            )
                        elif (
                            result.status == "unchanged"
                            and planning.status == "updated"
                        ):
                            result = result.__class__(
                                status="updated", issue=planning.issue
                            )
                    if result.status not in ("missing", "invalid_state"):
                        tag_result = set_issue_tags(
                            session,
                            self.edit_issue_id,
                            self.edit_tag_ids,
                            now=clock,
                        )
                        if tag_result.status == "invalid":
                            session.rollback()
                            self.edit_form_error = (
                                tag_result.error or "Unable to save changes."
                            )
                            return
                        if tag_result.status == "invalid_state":
                            result = result.__class__(
                                status="invalid_state", issue=tag_result.issue
                            )
                        elif result.status == "unchanged" and tag_result.status == "updated":
                            result = result.__class__(
                                status="updated", issue=tag_result.issue
                            )
                    if result.status == "updated":
                        session.commit()
                except Exception:
                    session.rollback()
                    logger.exception("Failed to update issue")
                    return rx.toast.error("Unable to save changes.")

            if result.status == "missing":
                self.edit_form_error = ""
                self.show_edit_issue = False
                self.load_issues()
                self._reload_detail_quietly()
                return rx.toast.error("That issue no longer exists.")
            if result.status == "invalid_state":
                self.edit_form_error = ""
                self.show_edit_issue = False
                self.load_issues()
                self._reload_detail_quietly()
                return rx.toast.error("Archived issues cannot be edited.")

            edited_id = self.edit_issue_id
            self.edit_form_error = ""
            self.show_edit_issue = False
            if result.status == "unchanged":
                return
            self.load_issues()
            if (
                self._on_issue_detail_page()
                and self.detail_issue_id is not None
                and self.detail_issue_id == edited_id
            ):
                self._load_issue_detail(show_loading=False)
            return rx.toast.success("Changes saved.")
        finally:
            self.is_saving_issue = False

    def open_delete_issue(self, issue_id: int | None, title: str):
        """Open the delete confirmation dialog for an issue."""
        if issue_id is None:
            return
        self.delete_issue_id = issue_id
        self.delete_issue_title = title
        self.show_delete_issue = True

    def close_delete_issue(self):
        """Close the delete confirmation dialog."""
        self.show_delete_issue = False
        self.delete_issue_id = None
        self.delete_issue_title = ""

    def set_delete_issue_open(self, is_open: bool):
        """Keep the delete dialog in sync with Escape and outside clicks."""
        self.show_delete_issue = is_open
        if not is_open:
            self.delete_issue_id = None
            self.delete_issue_title = ""

    def delete_issue(self):
        """Delete the selected issue after confirmation."""
        if self.is_deleting_issue:
            return
        if self.delete_issue_id is None:
            self.show_delete_issue = False
            return rx.toast.error("That issue no longer exists.")

        on_detail = self._on_issue_detail_page()
        deleted_id = self.delete_issue_id

        self.is_deleting_issue = True
        yield
        try:
            with rx.session() as session:
                try:
                    result = persist_delete_issue(session, self.delete_issue_id)
                    if result.status == "deleted":
                        session.commit()
                except Exception:
                    session.rollback()
                    logger.exception("Failed to delete issue")
                    return rx.toast.error("Unable to delete issue.")

            self.show_delete_issue = False
            self.delete_issue_id = None
            self.delete_issue_title = ""
            self.load_issues()
            if result.status == "missing":
                if on_detail and self.detail_issue_id == deleted_id:
                    self._load_issue_detail(show_loading=False)
                return rx.toast.error("That issue no longer exists.")
            if result.status == "invalid_state":
                if on_detail and self.detail_issue_id == deleted_id:
                    self._load_issue_detail(show_loading=False)
                return rx.toast.error("Archive the issue before permanently deleting it.")
            if on_detail and self.detail_issue_id == deleted_id:
                self._clear_issue_detail()
                archived_list = issues_path(
                    IssueFilters(scope_filter=SCOPE_ARCHIVED)
                )
                return [
                    rx.toast.success("Issue permanently deleted."),
                    rx.redirect(archived_list),
                ]
            return rx.toast.success("Issue permanently deleted.")
        finally:
            self.is_deleting_issue = False

    def open_archive_issue(self, issue_id: int | None, title: str):
        """Open the archive confirmation dialog for an issue."""
        if issue_id is None:
            return
        self.archive_issue_id = issue_id
        self.archive_issue_title = title
        self.show_archive_issue = True

    def close_archive_issue(self):
        """Close the archive confirmation dialog."""
        self.show_archive_issue = False
        self.archive_issue_id = None
        self.archive_issue_title = ""

    def set_archive_issue_open(self, is_open: bool):
        """Keep the archive dialog in sync with Escape and outside clicks."""
        self.show_archive_issue = is_open
        if not is_open:
            self.archive_issue_id = None
            self.archive_issue_title = ""

    def archive_issue(self):
        """Archive the selected issue after confirmation."""
        if self.is_archiving_issue:
            return
        if self.archive_issue_id is None:
            self.show_archive_issue = False
            return rx.toast.error("That issue no longer exists.")

        self.is_archiving_issue = True
        yield
        try:
            with rx.session() as session:
                try:
                    result = persist_archive_issue(session, self.archive_issue_id)
                    if result.status == "archived":
                        session.commit()
                except Exception:
                    session.rollback()
                    logger.exception("Failed to archive issue")
                    return rx.toast.error("Unable to archive issue.")

            self.show_archive_issue = False
            self.archive_issue_id = None
            self.archive_issue_title = ""
            self.load_issues()
            self._reload_detail_quietly()
            if result.status == "missing":
                return rx.toast.error("That issue no longer exists.")
            if result.status == "unchanged":
                return
            return rx.toast.success("Issue archived.")
        finally:
            self.is_archiving_issue = False

    def restore_issue(self, issue_id: int | None):
        """Restore an archived issue without a confirmation dialog."""
        if self.is_restoring_issue:
            return
        if issue_id is None:
            return rx.toast.error("That issue no longer exists.")

        self.is_restoring_issue = True
        yield
        try:
            with rx.session() as session:
                try:
                    result = persist_restore_issue(session, issue_id)
                    if result.status == "restored":
                        session.commit()
                except Exception:
                    session.rollback()
                    logger.exception("Failed to restore issue")
                    return rx.toast.error("Unable to restore issue.")

            self.load_issues()
            self._reload_detail_quietly()
            if result.status == "missing":
                return rx.toast.error("That issue no longer exists.")
            if result.status == "unchanged":
                return
            return rx.toast.success("Issue restored.")
        finally:
            self.is_restoring_issue = False

    def _persist_status_change(self, issue_id: int, new_status: str):
        """Apply a status mutation. Does not reload UI or toast."""
        with rx.session() as session:
            try:
                result = persist_update_issue_status(session, issue_id, new_status)
                if result.status == "updated":
                    session.commit()
                return result
            except Exception:
                session.rollback()
                logger.exception("Failed to update status")
                return None

    def move_issue_status(self, issue_id: int, new_status: str):
        """Change status from the Board, then reload the filtered population."""
        if self.is_updating_status:
            return
        if new_status not in STATUSES:
            return

        self.is_updating_status = True
        yield
        try:
            result = self._persist_status_change(issue_id, new_status)
            if result is None:
                return rx.toast.error("Unable to update status.")
            if result.status == "invalid":
                return
            if result.status == "invalid_state":
                self.load_issues()
                return rx.toast.error("Archived issues cannot change status.")
            if result.status == "missing":
                self.load_issues()
                return rx.toast.error("That issue no longer exists.")
            if result.status == "unchanged":
                return
            self.load_issues()
            return rx.toast.success("Status updated.")
        finally:
            self.is_updating_status = False

    def update_issue_status(self, new_status: str):
        """Change status from the detail page using the database as source of truth."""
        if self.is_updating_status:
            return
        if new_status not in STATUSES:
            return
        issue_id = self.detail_issue_id
        if issue_id is None:
            return

        self.is_updating_status = True
        yield
        try:
            result = self._persist_status_change(issue_id, new_status)
            if result is None:
                self._load_issue_detail(show_loading=False)
                return rx.toast.error("Unable to update status.")
            if result.status == "invalid":
                return
            if result.status == "invalid_state":
                self._load_issue_detail(show_loading=False)
                return rx.toast.error("Archived issues cannot change status.")
            if result.status == "unchanged" and result.issue is not None:
                self.detail_status = result.issue.status
                return
            if result.status == "missing":
                self._load_issue_detail(show_loading=False)
                self.load_issues()
                return rx.toast.error("That issue no longer exists.")
            if result.status == "unchanged":
                return
            self.load_issues()
            self._load_issue_detail(show_loading=False)
            return rx.toast.success("Status updated.")
        finally:
            self.is_updating_status = False

    def _parse_due_date(self, value: str) -> date | None:
        return parse_iso_date(value)

    def _refresh_milestone_options(self, current_id: int | None = None) -> None:
        with rx.session() as session:
            options = load_milestone_options(session)
            if current_id is not None:
                current = session.get(Milestone, current_id)
                if current is not None and current.completed_at is not None:
                    options = options + [completed_option(current)]
            self.milestone_select_options = options

    def _milestone_id_for_label(self, label: str) -> int | None:
        if label in ("", NO_MILESTONE_LABEL):
            return None
        for item in self.milestone_select_options:
            if item.get("label") == label:
                found = item.get("id")
                return int(found) if found is not None else None
        return None

    def _milestone_label_for_id(self, milestone_id: int) -> str:
        for item in self.milestone_select_options:
            if item.get("id") == milestone_id:
                return str(item.get("label") or "")
        return NO_MILESTONE_LABEL

    def _on_milestone_detail_page(self) -> bool:
        return self.router.route_id == MILESTONE_DETAIL_ROUTE

    def _reload_milestone_surfaces(self) -> None:
        self.load_milestones()
        if self._on_milestone_detail_page():
            self._load_milestone_detail(show_loading=False)

    def load_milestones(self):
        """Load Active/Completed Milestone cards for the list page."""
        with rx.session() as session:
            today = calendar_today()
            active, completed = milestone_list_rows(session, today)
        self.active_milestone_rows = active
        self.completed_milestone_rows = completed
        self.milestones_loaded = True

    def load_milestone_detail(self):
        self._load_milestone_detail(show_loading=True)

    def _clear_milestone_detail(self) -> None:
        self.milestone_detail_found = False
        self.milestone_detail_loading = False
        self.milestone_detail_id = 0
        self.milestone_detail_name = ""
        self.milestone_detail_description = ""
        self.milestone_detail_due_label = ""
        self.milestone_detail_due_state = ""
        self.milestone_detail_is_completed = False
        self.milestone_detail_completed_at = ""
        self.milestone_detail_progress = ""
        self.milestone_detail_active_issues = []
        self.milestone_detail_archived_issues = []

    def _load_milestone_detail(self, show_loading: bool = True):
        if show_loading:
            self.milestone_detail_loading = True
            self.milestone_detail_found = False
        raw = str(self.milestone_id or "")
        try:
            milestone_pk = int(raw)
        except (TypeError, ValueError):
            self._clear_milestone_detail()
            return
        with rx.session() as session:
            milestone = milestone_by_id(session, milestone_pk)
            if milestone is None:
                self._clear_milestone_detail()
                return
            today = calendar_today()
            due_state = milestone_due_state(
                milestone.due_date, milestone.completed_at, today
            )
            assigned = issues_for_milestone(session, milestone_pk)
            active_issues, archived_issues = milestone_issue_rows(assigned, today)
            progress = milestone_progress(session, milestone_pk)
            self.milestone_detail_found = True
            self.milestone_detail_loading = False
            self.milestone_detail_id = milestone.id or 0
            self.milestone_detail_name = milestone.name
            self.milestone_detail_description = milestone.description
            self.milestone_detail_due_label = (
                format_due_label(milestone.due_date, due_state) or "No due date"
            )
            self.milestone_detail_due_state = due_state
            self.milestone_detail_is_completed = milestone.completed_at is not None
            self.milestone_detail_completed_at = _format_date(milestone.completed_at)
            self.milestone_detail_progress = progress["summary"]
            self.milestone_detail_active_issues = active_issues
            self.milestone_detail_archived_issues = archived_issues

    def open_create_milestone(self):
        self.editing_milestone_id = None
        self.milestone_name_draft = ""
        self.milestone_description_draft = ""
        self.milestone_due_draft = ""
        self.milestone_form_error = ""
        self.show_create_milestone = True

    def close_create_milestone(self):
        self.show_create_milestone = False
        self.milestone_form_error = ""

    def set_create_milestone_open(self, is_open: bool):
        if is_open:
            self.open_create_milestone()
            return
        self.show_create_milestone = False
        self.milestone_form_error = ""

    def open_edit_milestone(self, milestone_id: int):
        with rx.session() as session:
            milestone = session.get(Milestone, milestone_id)
            if milestone is None:
                return rx.toast.error("That milestone no longer exists.")
            if milestone.completed_at is not None:
                return rx.toast.error("Completed milestones cannot be edited.")
        self.editing_milestone_id = milestone.id
        self.milestone_name_draft = milestone.name
        self.milestone_description_draft = milestone.description
        self.milestone_due_draft = (
            milestone.due_date.isoformat() if milestone.due_date else ""
        )
        self.milestone_form_error = ""
        self.show_edit_milestone = True

    def close_edit_milestone(self):
        self.show_edit_milestone = False
        self.milestone_form_error = ""
        self.editing_milestone_id = None

    def set_edit_milestone_open(self, is_open: bool):
        self.show_edit_milestone = is_open
        if not is_open:
            self.milestone_form_error = ""
            self.editing_milestone_id = None

    def set_milestone_name_draft(self, value: str):
        self.milestone_name_draft = value
        self.milestone_form_error = ""

    def set_milestone_description_draft(self, value: str):
        self.milestone_description_draft = value
        self.milestone_form_error = ""

    def set_milestone_due_draft(self, value: str):
        self.milestone_due_draft = value
        self.milestone_form_error = ""

    def save_milestone(self):
        if self.is_saving_milestone:
            return
        try:
            due_date = self._parse_due_date(self.milestone_due_draft)
        except ValueError:
            self.milestone_form_error = "Due date is invalid."
            return
        self.is_saving_milestone = True
        yield
        try:
            with rx.session() as session:
                try:
                    if self.editing_milestone_id is None:
                        result = persist_create_milestone(
                            session,
                            name=self.milestone_name_draft,
                            description=self.milestone_description_draft,
                            due_date=due_date,
                        )
                    else:
                        result = persist_update_milestone(
                            session,
                            self.editing_milestone_id,
                            name=self.milestone_name_draft,
                            description=self.milestone_description_draft,
                            due_date=due_date,
                        )
                    if result.status in ("created", "updated"):
                        session.commit()
                    else:
                        session.rollback()
                except Exception:
                    session.rollback()
                    logger.exception("Failed to save milestone")
                    return rx.toast.error("Unable to save milestone.")
            if result.status == "invalid":
                self.milestone_form_error = result.error or "Unable to save milestone."
                return
            if result.status == "missing":
                self.show_create_milestone = False
                self.show_edit_milestone = False
                self._reload_milestone_surfaces()
                return rx.toast.error("That milestone no longer exists.")
            if result.status == "invalid_state":
                self.show_edit_milestone = False
                self._reload_milestone_surfaces()
                return rx.toast.error("Completed milestones cannot be edited.")
            self.show_create_milestone = False
            self.show_edit_milestone = False
            self.editing_milestone_id = None
            self.milestone_form_error = ""
            if result.status == "unchanged":
                return
            self._reload_milestone_surfaces()
            if result.status == "created":
                return rx.toast.success("Milestone created.")
            return rx.toast.success("Milestone updated.")
        finally:
            self.is_saving_milestone = False

    def complete_milestone(self, milestone_id: int):
        if self.is_saving_milestone:
            return
        self.is_saving_milestone = True
        yield
        try:
            with rx.session() as session:
                try:
                    result = persist_complete_milestone(session, milestone_id)
                    if result.status == "completed":
                        session.commit()
                    else:
                        session.rollback()
                except Exception:
                    session.rollback()
                    logger.exception("Failed to complete milestone")
                    return rx.toast.error("Unable to complete milestone.")
            if result.status == "missing":
                self._reload_milestone_surfaces()
                return rx.toast.error("That milestone no longer exists.")
            self._reload_milestone_surfaces()
            if result.status == "unchanged":
                return
            return rx.toast.success("Milestone completed.")
        finally:
            self.is_saving_milestone = False

    def reopen_milestone(self, milestone_id: int):
        if self.is_saving_milestone:
            return
        self.is_saving_milestone = True
        yield
        try:
            with rx.session() as session:
                try:
                    result = persist_reopen_milestone(session, milestone_id)
                    if result.status == "reopened":
                        session.commit()
                    else:
                        session.rollback()
                except Exception:
                    session.rollback()
                    logger.exception("Failed to reopen milestone")
                    return rx.toast.error("Unable to reopen milestone.")
            if result.status == "missing":
                self._reload_milestone_surfaces()
                return rx.toast.error("That milestone no longer exists.")
            self._reload_milestone_surfaces()
            if result.status == "unchanged":
                return
            return rx.toast.success("Milestone reopened.")
        finally:
            self.is_saving_milestone = False
