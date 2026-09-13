"""Issue mutation and validation. Session is injected; caller commits."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Mapping

from sqlalchemy import delete
from sqlmodel import Session

from trackr.activity import changed_fields
from trackr.constants import (
    ACTIVITY_CREATED,
    ACTIVITY_FIELD_CHANGED,
    CATEGORIES,
    DEFAULT_CATEGORY,
    DEFAULT_PRIORITY,
    DEFAULT_STATUS,
    PRIORITIES,
    STATUSES,
    TITLE_MAX_LENGTH,
)
from trackr.models import Issue, IssueActivity, utc_now


@dataclass(frozen=True)
class CreateResult:
    status: Literal["created", "invalid"]
    issue: Issue | None = None
    error: str | None = None


@dataclass(frozen=True)
class UpdateResult:
    status: Literal["updated", "unchanged", "missing", "invalid"]
    issue: Issue | None = None
    error: str | None = None


@dataclass(frozen=True)
class DeleteResult:
    status: Literal["deleted", "missing"]


def _clock(now: datetime | None) -> datetime:
    return now if now is not None else utc_now()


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
) -> CreateResult:
    """Insert an Issue and its Created activity. Does not commit."""
    error, cleaned = validate_issue_form(form_data)
    if error or cleaned is None:
        return CreateResult(status="invalid", error=error)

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
    return CreateResult(status="created", issue=issue)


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


def delete_issue(session: Session, issue_id: int) -> DeleteResult:
    """Delete activity rows then the issue. Does not commit."""
    issue = session.get(Issue, issue_id)
    if issue is None:
        return DeleteResult(status="missing")
    session.exec(
        delete(IssueActivity).where(IssueActivity.issue_id == issue.id)
    )
    session.delete(issue)
    session.flush()
    return DeleteResult(status="deleted")
