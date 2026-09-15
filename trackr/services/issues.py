"""Issue mutation and validation. Session is injected; caller commits."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from collections.abc import Sequence
from typing import Literal, Mapping

from sqlalchemy import delete
from sqlmodel import Session

from trackr.activity import changed_fields
from trackr.constants import (
    ACTIVITY_ARCHIVED,
    ACTIVITY_CREATED,
    ACTIVITY_DUE_DATE_CHANGED,
    ACTIVITY_DUE_DATE_REMOVED,
    ACTIVITY_DUE_DATE_SET,
    ACTIVITY_FIELD_CHANGED,
    ACTIVITY_MILESTONE_ASSIGNED,
    ACTIVITY_MILESTONE_CHANGED,
    ACTIVITY_MILESTONE_REMOVED,
    ACTIVITY_RESTORED,
    CATEGORIES,
    DEFAULT_CATEGORY,
    DEFAULT_PRIORITY,
    DEFAULT_STATUS,
    PRIORITIES,
    STATUSES,
    TITLE_MAX_LENGTH,
)
from trackr.models import Issue, IssueActivity, IssueTag, Milestone, utc_now
from trackr.planning import due_date_to_iso
from trackr.services.relations import cleanup_issue_relations
from trackr.services.subtasks import (
    cleanup_deleted_issue_hierarchy,
    set_issue_parent,
    validate_parent_link,
)
from trackr.services.tags import set_issue_tags


@dataclass(frozen=True)
class CreateResult:
    status: Literal["created", "invalid"]
    issue: Issue | None = None
    error: str | None = None


@dataclass(frozen=True)
class UpdateResult:
    status: Literal["updated", "unchanged", "missing", "invalid", "invalid_state"]
    issue: Issue | None = None
    error: str | None = None


@dataclass(frozen=True)
class DeleteResult:
    status: Literal["deleted", "missing", "invalid_state"]


@dataclass(frozen=True)
class ArchiveResult:
    status: Literal["archived", "unchanged", "missing"]
    issue: Issue | None = None


@dataclass(frozen=True)
class RestoreResult:
    status: Literal["restored", "unchanged", "missing"]
    issue: Issue | None = None


def _clock(now: datetime | None) -> datetime:
    return now if now is not None else utc_now()


def _is_archived(issue: Issue) -> bool:
    return issue.archived_at is not None


def _choice_or_default(
    value: str | None, allowed: tuple[str, ...], default: str
) -> str | None:
    """Return a valid choice, the default if blank, or None if invalid."""
    if not value:
        return default
    if value in allowed:
        return value
    return None


def validate_issue_form(
    form_data: Mapping[str, str | None],
) -> tuple[str | None, dict | None]:
    """Validate submitted form data. Returns (error, cleaned fields)."""
    title = (form_data.get("title") or "").strip()
    if not title:
        return "Title is required.", None
    if len(title) > TITLE_MAX_LENGTH:
        return f"Title must be {TITLE_MAX_LENGTH} characters or fewer.", None

    status = _choice_or_default(
        (form_data.get("status") or "").strip(), STATUSES, DEFAULT_STATUS
    )
    if status is None:
        return "Status is invalid.", None

    priority = _choice_or_default(
        (form_data.get("priority") or "").strip(), PRIORITIES, DEFAULT_PRIORITY
    )
    if priority is None:
        return "Priority is invalid.", None

    category = _choice_or_default(
        (form_data.get("category") or "").strip(), CATEGORIES, DEFAULT_CATEGORY
    )
    if category is None:
        return "Category is invalid.", None

    assignee = (form_data.get("assignee") or "").strip() or None
    description = (form_data.get("description") or "").strip()

    return None, {
        "title": title,
        "description": description,
        "status": status,
        "priority": priority,
        "category": category,
        "assignee": assignee,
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


def create_issue(
    session: Session,
    form_data: Mapping[str, str | None],
    *,
    now: datetime | None = None,
    tag_ids: Sequence[int] = (),
    parent_issue_id: int | None = None,
    due_date: date | None = None,
    milestone_id: int | None = None,
) -> CreateResult:
    """Insert an Issue, Created activity, optional planning, tags, and parent."""
    error, cleaned = validate_issue_form(form_data)
    if error or cleaned is None:
        return CreateResult(status="invalid", error=error)

    if parent_issue_id is not None:
        parent = session.get(Issue, parent_issue_id)
        failure = validate_parent_link(
            session, child=None, parent=parent, require_active=True
        )
        if failure is not None:
            if failure.status == "missing":
                return CreateResult(status="invalid", error="Parent issue was not found.")
            return CreateResult(
                status="invalid",
                error=failure.error or "Parent issue is invalid.",
            )
    if milestone_id is not None:
        target = session.get(Milestone, milestone_id)
        if target is None:
            return CreateResult(status="invalid", error="Milestone was not found.")
        if target.completed_at is not None:
            return CreateResult(
                status="invalid",
                error="Completed milestones cannot receive new assignments.",
            )

    clock = _clock(now)
    issue = Issue(
        title=cleaned["title"],
        description=cleaned["description"],
        status=cleaned["status"],
        priority=cleaned["priority"],
        category=cleaned["category"],
        assignee=cleaned["assignee"],
        created_at=clock,
        updated_at=clock,
        resolved_at=clock if cleaned["status"] == "Resolved" else None,
        archived_at=None,
    )
    session.add(issue)
    session.flush()
    session.add(
        IssueActivity(
            issue_id=issue.id,
            event_type=ACTIVITY_CREATED,
            created_at=clock,
        )
    )
    session.flush()
    if issue.id is None:
        return CreateResult(status="invalid", error="Unable to create issue.")
    if due_date is not None or milestone_id is not None:
        planning = set_issue_planning(
            session,
            issue.id,
            due_date=due_date,
            milestone_id=milestone_id,
            now=clock,
        )
        if planning.status == "invalid":
            return CreateResult(
                status="invalid",
                error=planning.error or "Planning details are invalid.",
            )
        if planning.status in ("missing", "invalid_state"):
            return CreateResult(
                status="invalid",
                error="Unable to save planning details.",
            )
    if tag_ids:
        tag_result = set_issue_tags(session, issue.id, tag_ids, now=clock)
        if tag_result.status != "updated":
            return CreateResult(
                status="invalid",
                error=tag_result.error or "One or more tags are invalid.",
            )
    if parent_issue_id is not None:
        parent_result = set_issue_parent(
            session, issue.id, parent_issue_id, now=clock
        )
        if parent_result.status != "updated":
            return CreateResult(
                status="invalid",
                error=parent_result.error or "Unable to assign parent.",
            )
    session.flush()
    return CreateResult(status="created", issue=issue)


def set_issue_planning(
    session: Session,
    issue_id: int,
    *,
    due_date: date | None,
    milestone_id: int | None,
    now: datetime | None = None,
) -> UpdateResult:
    """Set due date and Milestone with semantic activity. Does not commit."""
    issue = session.get(Issue, issue_id)
    if issue is None:
        return UpdateResult(status="missing")
    if _is_archived(issue):
        return UpdateResult(status="invalid_state", issue=issue)

    target: Milestone | None = None
    if milestone_id is not None:
        target = session.get(Milestone, milestone_id)
        if target is None:
            return UpdateResult(
                status="invalid",
                error="Milestone was not found.",
                issue=issue,
            )
        if target.completed_at is not None and issue.milestone_id != milestone_id:
            return UpdateResult(
                status="invalid",
                error="Completed milestones cannot receive new assignments.",
                issue=issue,
            )

    due_changed = issue.due_date != due_date
    milestone_changed = issue.milestone_id != milestone_id
    if not due_changed and not milestone_changed:
        return UpdateResult(status="unchanged", issue=issue)

    clock = _clock(now)
    if due_changed:
        old_iso = due_date_to_iso(issue.due_date)
        new_iso = due_date_to_iso(due_date)
        if issue.due_date is None:
            event_type = ACTIVITY_DUE_DATE_SET
        elif due_date is None:
            event_type = ACTIVITY_DUE_DATE_REMOVED
        else:
            event_type = ACTIVITY_DUE_DATE_CHANGED
        session.add(
            IssueActivity(
                issue_id=issue.id,
                event_type=event_type,
                old_value=old_iso,
                new_value=new_iso,
                created_at=clock,
            )
        )
        issue.due_date = due_date
    if milestone_changed:
        previous = (
            session.get(Milestone, issue.milestone_id)
            if issue.milestone_id is not None
            else None
        )
        old_name = previous.name if previous is not None else None
        new_name = target.name if target is not None else None
        if issue.milestone_id is None:
            event_type = ACTIVITY_MILESTONE_ASSIGNED
        elif milestone_id is None:
            event_type = ACTIVITY_MILESTONE_REMOVED
        else:
            event_type = ACTIVITY_MILESTONE_CHANGED
        session.add(
            IssueActivity(
                issue_id=issue.id,
                event_type=event_type,
                old_value=old_name,
                new_value=new_name,
                created_at=clock,
            )
        )
        issue.milestone_id = milestone_id
    issue.updated_at = clock
    session.add(issue)
    session.flush()
    return UpdateResult(status="updated", issue=issue)


def update_issue(
    session: Session,
    issue_id: int,
    form_data: Mapping[str, str | None],
    *,
    now: datetime | None = None,
) -> UpdateResult:
    """Apply a field edit. Does not commit."""
    error, cleaned = validate_issue_form(form_data)
    if error or cleaned is None:
        return UpdateResult(status="invalid", error=error)

    issue = session.get(Issue, issue_id)
    if issue is None:
        return UpdateResult(status="missing")
    if _is_archived(issue):
        return UpdateResult(status="invalid_state", issue=issue)

    changes = changed_fields(issue, cleaned)
    if not changes:
        return UpdateResult(status="unchanged", issue=issue)

    clock = _clock(now)
    previous_status = issue.status
    new_status = cleaned["status"]
    issue.title = cleaned["title"]
    issue.description = cleaned["description"]
    apply_status_transition(issue, previous_status, new_status, clock)
    issue.status = new_status
    issue.priority = cleaned["priority"]
    issue.category = cleaned["category"]
    issue.assignee = cleaned["assignee"]
    issue.updated_at = clock
    session.add(issue)
    for change in changes:
        session.add(
            IssueActivity(
                issue_id=issue.id,
                event_type=ACTIVITY_FIELD_CHANGED,
                field_name=change["field_name"],
                old_value=change["old_value"],
                new_value=change["new_value"],
                created_at=clock,
            )
        )
    session.flush()
    return UpdateResult(status="updated", issue=issue)


def update_issue_status(
    session: Session,
    issue_id: int,
    new_status: str,
    *,
    now: datetime | None = None,
) -> UpdateResult:
    """Change only status. Does not commit."""
    if new_status not in STATUSES:
        return UpdateResult(status="invalid", error="Status is invalid.")

    issue = session.get(Issue, issue_id)
    if issue is None:
        return UpdateResult(status="missing")
    if _is_archived(issue):
        return UpdateResult(status="invalid_state", issue=issue)

    previous_status = issue.status
    if new_status == previous_status:
        return UpdateResult(status="unchanged", issue=issue)

    clock = _clock(now)
    apply_status_transition(issue, previous_status, new_status, clock)
    issue.status = new_status
    issue.updated_at = clock
    session.add(issue)
    session.add(
        IssueActivity(
            issue_id=issue.id,
            event_type=ACTIVITY_FIELD_CHANGED,
            field_name="status",
            old_value=previous_status,
            new_value=new_status,
            created_at=clock,
        )
    )
    session.flush()
    return UpdateResult(status="updated", issue=issue)


def delete_issue(
    session: Session, issue_id: int, *, now: datetime | None = None
) -> DeleteResult:
    """Permanently delete an archived issue and relationship metadata. Does not commit."""
    issue = session.get(Issue, issue_id)
    if issue is None:
        return DeleteResult(status="missing")
    if not _is_archived(issue):
        return DeleteResult(status="invalid_state")
    clock = _clock(now)
    cleanup_issue_relations(session, issue, now=clock)
    cleanup_deleted_issue_hierarchy(session, issue, now=clock)
    session.exec(delete(IssueTag).where(IssueTag.issue_id == issue.id))
    session.exec(
        delete(IssueActivity).where(IssueActivity.issue_id == issue.id)
    )
    session.delete(issue)
    session.flush()
    return DeleteResult(status="deleted")


def archive_issue(
    session: Session,
    issue_id: int,
    *,
    now: datetime | None = None,
) -> ArchiveResult:
    """Mark an active issue archived. Does not commit."""
    issue = session.get(Issue, issue_id)
    if issue is None:
        return ArchiveResult(status="missing")
    if _is_archived(issue):
        return ArchiveResult(status="unchanged", issue=issue)

    clock = _clock(now)
    issue.archived_at = clock
    issue.updated_at = clock
    session.add(issue)
    session.add(
        IssueActivity(
            issue_id=issue.id,
            event_type=ACTIVITY_ARCHIVED,
            created_at=clock,
        )
    )
    session.flush()
    return ArchiveResult(status="archived", issue=issue)


def restore_issue(
    session: Session,
    issue_id: int,
    *,
    now: datetime | None = None,
) -> RestoreResult:
    """Clear archived_at on an archived issue. Does not commit."""
    issue = session.get(Issue, issue_id)
    if issue is None:
        return RestoreResult(status="missing")
    if not _is_archived(issue):
        return RestoreResult(status="unchanged", issue=issue)

    clock = _clock(now)
    issue.archived_at = None
    issue.updated_at = clock
    session.add(issue)
    session.add(
        IssueActivity(
            issue_id=issue.id,
            event_type=ACTIVITY_RESTORED,
            created_at=clock,
        )
    )
    session.flush()
    return RestoreResult(status="restored", issue=issue)
