"""Shared application state and database-backed issue loading."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import TypedDict

import reflex as rx
from sqlalchemy import delete
from sqlmodel import case, or_, select

from trackr.activity import ActivityRow, DashboardActivityRow, changed_fields, to_activity_row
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
    most_active_issues as load_most_active_issues,
    needs_attention as load_needs_attention,
    priority_breakdown,
    recent_activity_feed,
    reopened_issue_count,
    resolution_from_rows,
    resolved_issue_rows,
    status_change_count,
    status_summary,
    unresolved_issue_rows,
)
from trackr.constants import (
    ACTIVITY_CREATED,
    ACTIVITY_FIELD_CHANGED,
    CATEGORIES,
    DEFAULT_CATEGORY,
    DEFAULT_PRIORITY,
    DEFAULT_SORT,
    DEFAULT_STATUS,
    FILTER_ALL,
    PRIORITIES,
    PRIORITY_SORT_ORDER,
    STATUSES,
    TITLE_MAX_LENGTH,
)
from trackr.models import Issue, IssueActivity, utc_now

logger = logging.getLogger(__name__)

RECENT_ISSUE_LIMIT = 5
ISSUE_DETAIL_ROUTE = "/issues/[issue_id]"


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


class IssueFormData(TypedDict):
    """Named fields submitted by the create-issue form."""

    title: str
    description: str
    status: str
    priority: str
    category: str
    assignee: str


def _format_date(value: datetime | None) -> str:
    return value.strftime("%-d %b %Y") if value else ""


def _format_datetime(value: datetime | None) -> str:
    """Human-readable timestamp for the issue detail page."""
    if value is None:
        return "—"
    return value.strftime("%-d %b %Y, %-I:%M %p")


def _to_issue_row(issue: Issue) -> IssueRow:
    return {
        "id": issue.id or 0,
        "title": issue.title,
        "status": issue.status,
        "priority": issue.priority,
        "category": issue.category,
        "assignee": issue.assignee or "Unassigned",
        "created_at": _format_date(issue.created_at),
        "updated_at": _format_date(issue.updated_at),
    }


def apply_status_transition(
    issue: Issue,
    previous_status: str,
    new_status: str,
    now: datetime,
) -> None:
    """Update resolved_at for a status change. Does not set issue.status."""
    if previous_status != "Resolved" and new_status == "Resolved":
        issue.resolved_at = now
    elif previous_status == "Resolved" and new_status != "Resolved":
        issue.resolved_at = None


def _choice_or_default(
    value: str | None, allowed: tuple[str, ...], default: str
) -> str | None:
    """Return a valid choice, the default if blank, or None if invalid."""
    if not value:
        return default
    if value in allowed:
        return value
    return None


def _validate_issue_form(
    form_data: IssueFormData,
) -> tuple[str | None, dict | None]:
    """Validate submitted form data. Returns (error, cleaned fields)."""
    title = form_data.get("title", "").strip()
    if not title:
        return "Title is required.", None
    if len(title) > TITLE_MAX_LENGTH:
        return f"Title must be {TITLE_MAX_LENGTH} characters or fewer.", None

    status = _choice_or_default(
        form_data.get("status", "").strip(), STATUSES, DEFAULT_STATUS
    )
    if status is None:
        return "Status is invalid.", None

    priority = _choice_or_default(
        form_data.get("priority", "").strip(), PRIORITIES, DEFAULT_PRIORITY
    )
    if priority is None:
        return "Priority is invalid.", None

    category = _choice_or_default(
        form_data.get("category", "").strip(), CATEGORIES, DEFAULT_CATEGORY
    )
    if category is None:
        return "Category is invalid.", None

    assignee = form_data.get("assignee", "").strip() or None
    description = form_data.get("description", "").strip()

    return None, {
        "title": title,
        "description": description,
        "status": status,
        "priority": priority,
        "category": category,
        "assignee": assignee,
    }


def _filtered_issue_statement(
    search_query: str,
    status_filter: str,
    priority_filter: str,
    category_filter: str,
    sort_option: str,
):
    """Build a parameterized Issue query from the current filter state."""
    statement = select(Issue)
    query = search_query.strip()
    if query:
        pattern = f"%{query}%"
        statement = statement.where(
            or_(Issue.title.ilike(pattern), Issue.description.ilike(pattern))
        )
    if status_filter != FILTER_ALL:
        statement = statement.where(Issue.status == status_filter)
    if priority_filter != FILTER_ALL:
        statement = statement.where(Issue.priority == priority_filter)
    if category_filter != FILTER_ALL:
        statement = statement.where(Issue.category == category_filter)

    if sort_option == "Oldest":
        return statement.order_by(Issue.created_at.asc())
    if sort_option == "Recently Updated":
        return statement.order_by(Issue.updated_at.desc())
    if sort_option == "Priority":
        priority_rank = case(
            *[
                (Issue.priority == name, index)
                for index, name in enumerate(PRIORITY_SORT_ORDER)
            ],
            else_=len(PRIORITY_SORT_ORDER),
        )
        return statement.order_by(priority_rank, Issue.created_at.desc())
    return statement.order_by(Issue.created_at.desc())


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
    dashboard_avg_resolution_hours: float | None = None
    needs_attention: list[OldestRow] = []
    dashboard_recent_activity: list[DashboardActivityRow] = []
    dashboard_created_vs_resolved: list[CreatedResolvedRow] = []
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
    edit_form_error: str = ""
    show_delete_issue: bool = False
    delete_issue_id: int | None = None
    delete_issue_title: str = ""
    search_query: str = ""
    status_filter: str = FILTER_ALL
    priority_filter: str = FILTER_ALL
    category_filter: str = FILTER_ALL
    sort_option: str = DEFAULT_SORT
    has_issues: bool = False
    issues_loaded: bool = False
    dashboard_loaded: bool = False
    analytics_loaded: bool = False
    is_creating_issue: bool = False
    is_saving_issue: bool = False
    is_deleting_issue: bool = False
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
    detail_issue_found: bool = False
    detail_loading: bool = True
    detail_activity: list[ActivityRow] = []

    @rx.var
    def page_title(self) -> str:
        path = self.router.url.path
        if path == "/issues" or path.startswith("/issues/"):
            return "Issues"
        titles = {
            "/": "Dashboard",
            "/analytics": "Analytics",
            "/settings": "Settings",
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
            or self.sort_option != DEFAULT_SORT
        )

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
    def resolution_by_priority_chart(self) -> list[dict]:
        """Chart rows with numeric hours only; missing groups stay off the chart."""
        return [
            {"label": row["label"], "hours": row["hours"]}
            for row in self.resolution_by_priority
            if row["hours"] is not None
        ]

    @rx.var
    def dashboard_avg_resolution_label(self) -> str:
        hours = self.dashboard_avg_resolution_hours
        if hours is None:
            return "—"
        if hours < 48:
            return f"{hours:.1f} hours"
        return f"{hours / 24:.1f} days"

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
            unresolved_count, _unresolved_rate = critical_unresolved(session)
            avg_hours, _median, _by_priority = resolution_from_rows(
                resolved_issue_rows(session)
            )
            recent_records = list(
                session.exec(
                    select(Issue).order_by(Issue.created_at.desc()).limit(
                        RECENT_ISSUE_LIMIT
                    )
                ).all()
            )
            attention = load_needs_attention(session, now)
            activity = recent_activity_feed(session, _format_datetime)
            trend = created_vs_resolved(session)

        self.open_issues = str(open_count)
        self.critical_issues = str(unresolved_count)
        self.resolved_issues = str(resolved_count)
        self.resolution_rate = f"{rate:.1f}%"
        self.dashboard_critical_unresolved = unresolved_count
        self.dashboard_in_progress = in_progress_count
        self.dashboard_avg_resolution_hours = avg_hours
        self.recent_issues = [_to_issue_row(issue) for issue in recent_records]
        self.needs_attention = attention
        self.dashboard_recent_activity = activity
        self.dashboard_created_vs_resolved = trend
        self.has_issues = total > 0
        self.dashboard_loaded = True

    def load_issues(self):
        """Load filtered and sorted issues for the Issues table."""
        with rx.session() as session:
            existing_id = session.exec(select(Issue.id).limit(1)).first()
            statement = _filtered_issue_statement(
                self.search_query,
                self.status_filter,
                self.priority_filter,
                self.category_filter,
                self.sort_option,
            )
            records = list(session.exec(statement).all())

        self.has_issues = existing_id is not None
        self.issues = [_to_issue_row(issue) for issue in records]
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
        self.detail_issue_found = False
        self.detail_loading = False
        self.detail_activity = []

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
            self.detail_activity = [
                to_activity_row(row, _format_datetime) for row in records
            ]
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
        self.assignee_workload = workload
        self.analytics_loaded = True

    def set_search_query(self, value: str):
        self.search_query = value
        self.load_issues()

    def clear_search_query(self):
        self.search_query = ""
        self.load_issues()

    def set_status_filter(self, value: str):
        self.status_filter = value
        self.load_issues()

    def set_priority_filter(self, value: str):
        self.priority_filter = value
        self.load_issues()

    def set_category_filter(self, value: str):
        self.category_filter = value
        self.load_issues()

    def set_sort_option(self, value: str):
        self.sort_option = value
        self.load_issues()

    def clear_filters(self):
        """Reset search, filters, and sort, then reload the full list."""
        self.search_query = ""
        self.status_filter = FILTER_ALL
        self.priority_filter = FILTER_ALL
        self.category_filter = FILTER_ALL
        self.sort_option = DEFAULT_SORT
        self.load_issues()

    def _open_create_dialog(self):
        """Open a fresh create dialog, remounting the form only on this open."""
        if not self.show_create_issue:
            self.create_form_key += 1
        self.form_error = ""
        self.show_create_issue = True

    def open_create_issue(self):
        """Open the create-issue dialog."""
        self._open_create_dialog()

    def close_create_issue(self):
        """Close the create-issue dialog."""
        self.form_error = ""
        self.show_create_issue = False

    def set_create_issue_open(self, is_open: bool):
        """Keep dialog state in sync with Escape and outside clicks."""
        if is_open:
            self._open_create_dialog()
            return
        self.show_create_issue = False
        self.form_error = ""

    def create_issue(self, form_data: IssueFormData):
        """Validate form data, insert a new Issue, and reload the list."""
        if self.is_creating_issue:
            return
        error, cleaned = _validate_issue_form(form_data)
        if error or cleaned is None:
            self.form_error = error or "Unable to create issue."
            return

        self.is_creating_issue = True
        yield
        try:
            new_issue = Issue(
                title=cleaned["title"],
                description=cleaned["description"],
                status=cleaned["status"],
                priority=cleaned["priority"],
                category=cleaned["category"],
                assignee=cleaned["assignee"],
                resolved_at=utc_now() if cleaned["status"] == "Resolved" else None,
            )

            with rx.session() as session:
                try:
                    session.add(new_issue)
                    session.flush()
                    session.add(
                        IssueActivity(
                            issue_id=new_issue.id,
                            event_type=ACTIVITY_CREATED,
                            created_at=new_issue.created_at,
                        )
                    )
                    session.commit()
                    session.refresh(new_issue)
                except Exception:
                    session.rollback()
                    logger.exception("Failed to create issue")
                    return rx.toast.error("Unable to create issue.")

            self.form_error = ""
            self.show_create_issue = False
            self.load_issues()
            return rx.toast.success("Issue created.")
        finally:
            self.is_creating_issue = False

    def open_edit_issue(self, issue_id: int | None):
        """Load an issue from the database into the edit dialog."""
        if issue_id is None:
            return
        with rx.session() as session:
            issue = session.get(Issue, issue_id)

        if issue is None:
            return rx.toast.error("That issue no longer exists.")

        self.edit_issue_id = issue.id
        self.edit_title = issue.title
        self.edit_description = issue.description
        self.edit_status = issue.status
        self.edit_priority = issue.priority
        self.edit_category = issue.category
        self.edit_assignee = issue.assignee or ""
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

    def save_issue(self):
        """Validate edit fields, update the Issue row, and reload the list."""
        if self.is_saving_issue:
            return
        form_data: IssueFormData = {
            "title": self.edit_title,
            "description": self.edit_description,
            "status": self.edit_status,
            "priority": self.edit_priority,
            "category": self.edit_category,
            "assignee": self.edit_assignee,
        }
        error, cleaned = _validate_issue_form(form_data)
        if error or cleaned is None:
            self.edit_form_error = error or "Unable to save changes."
            return

        if self.edit_issue_id is None:
            self.show_edit_issue = False
            return rx.toast.error("That issue no longer exists.")

        self.is_saving_issue = True
        yield
        try:
            with rx.session() as session:
                try:
                    missing = False
                    unchanged = False
                    issue = session.get(Issue, self.edit_issue_id)
                    if issue is None:
                        missing = True
                    else:
                        changes = changed_fields(issue, cleaned)
                        if not changes:
                            unchanged = True
                        else:
                            now = utc_now()
                            previous_status = issue.status
                            new_status = cleaned["status"]
                            issue.title = cleaned["title"]
                            issue.description = cleaned["description"]
                            apply_status_transition(
                                issue, previous_status, new_status, now
                            )
                            issue.status = new_status
                            issue.priority = cleaned["priority"]
                            issue.category = cleaned["category"]
                            issue.assignee = cleaned["assignee"]
                            issue.updated_at = now
                            session.add(issue)
                            for change in changes:
                                session.add(
                                    IssueActivity(
                                        issue_id=issue.id,
                                        event_type=ACTIVITY_FIELD_CHANGED,
                                        field_name=change["field_name"],
                                        old_value=change["old_value"],
                                        new_value=change["new_value"],
                                        created_at=now,
                                    )
                                )
                            session.commit()
                            session.refresh(issue)
                            missing = False
                except Exception:
                    session.rollback()
                    logger.exception("Failed to update issue")
                    return rx.toast.error("Unable to save changes.")

            if missing:
                self.edit_form_error = ""
                self.show_edit_issue = False
                self.load_issues()
                self._reload_detail_quietly()
                return rx.toast.error("That issue no longer exists.")

            edited_id = self.edit_issue_id
            self.edit_form_error = ""
            self.show_edit_issue = False
            if unchanged:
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
                    missing = False
                    issue = session.get(Issue, self.delete_issue_id)
                    if issue is None:
                        missing = True
                    else:
                        session.exec(
                            delete(IssueActivity).where(
                                IssueActivity.issue_id == issue.id
                            )
                        )
                        session.delete(issue)
                        session.commit()
                        missing = False
                except Exception:
                    session.rollback()
                    logger.exception("Failed to delete issue")
                    return rx.toast.error("Unable to delete issue.")

            self.show_delete_issue = False
            self.delete_issue_id = None
            self.delete_issue_title = ""
            self.load_issues()
            if missing:
                if on_detail and self.detail_issue_id == deleted_id:
                    self._load_issue_detail(show_loading=False)
                return rx.toast.error("That issue no longer exists.")
            if on_detail and self.detail_issue_id == deleted_id:
                self._clear_issue_detail()
                return [
                    rx.toast.success("Issue deleted."),
                    rx.redirect("/issues"),
                ]
            return rx.toast.success("Issue deleted.")
        finally:
            self.is_deleting_issue = False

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
            with rx.session() as session:
                try:
                    missing = False
                    unchanged = False
                    issue = session.get(Issue, issue_id)
                    if issue is None:
                        missing = True
                    else:
                        previous_status = issue.status
                        if new_status == previous_status:
                            self.detail_status = previous_status
                            unchanged = True
                        else:
                            now = utc_now()
                            apply_status_transition(
                                issue, previous_status, new_status, now
                            )
                            issue.status = new_status
                            issue.updated_at = now
                            session.add(issue)
                            session.add(
                                IssueActivity(
                                    issue_id=issue.id,
                                    event_type=ACTIVITY_FIELD_CHANGED,
                                    field_name="status",
                                    old_value=previous_status,
                                    new_value=new_status,
                                    created_at=now,
                                )
                            )
                            session.commit()
                            missing = False
                except Exception:
                    session.rollback()
                    logger.exception("Failed to update status")
                    self._load_issue_detail(show_loading=False)
                    return rx.toast.error("Unable to update status.")

            if missing:
                self._load_issue_detail(show_loading=False)
                self.load_issues()
                return rx.toast.error("That issue no longer exists.")
            if unchanged:
                return
            self.load_issues()
            self._load_issue_detail(show_loading=False)
            return rx.toast.success("Status updated.")
        finally:
            self.is_updating_status = False
