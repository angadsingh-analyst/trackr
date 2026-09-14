"""Parent/subtask mutations. Session is injected; caller commits."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlmodel import Session, select

from trackr.constants import (
    ACTIVITY_PARENT_REMOVED,
    ACTIVITY_PARENT_SET,
    ACTIVITY_SUBTASK_ADDED,
    ACTIVITY_SUBTASK_REMOVED,
)
from trackr.issue_relations import issue_snapshot
from trackr.models import Issue, IssueActivity, utc_now
from trackr.queries.subtasks import has_children


@dataclass(frozen=True)
class ParentResult:
    status: Literal["updated", "unchanged", "missing", "invalid", "invalid_state"]
    issue: Issue | None = None
    error: str | None = None


def _clock(now: datetime | None) -> datetime:
    return now if now is not None else utc_now()


def _is_archived(issue: Issue) -> bool:
    return issue.archived_at is not None


def _touch(issue: Issue, clock: datetime) -> None:
    issue.updated_at = clock


def _write_parent_activity(
    session: Session,
    *,
    child: Issue,
    parent: Issue,
    added: bool,
    clock: datetime,
) -> None:
    session.add(
        IssueActivity(
            issue_id=child.id,
            event_type=ACTIVITY_PARENT_SET if added else ACTIVITY_PARENT_REMOVED,
            new_value=issue_snapshot(parent) if added else None,
            old_value=None if added else issue_snapshot(parent),
            created_at=clock,
        )
    )
    session.add(
        IssueActivity(
            issue_id=parent.id,
            event_type=ACTIVITY_SUBTASK_ADDED if added else ACTIVITY_SUBTASK_REMOVED,
            new_value=issue_snapshot(child) if added else None,
            old_value=None if added else issue_snapshot(child),
            created_at=clock,
        )
    )


def validate_parent_link(
    session: Session,
    *,
    child: Issue | None,
    parent: Issue | None,
    require_active: bool,
) -> ParentResult | None:
    """Return a failure result, or None if the assignment is allowed.

    `child` may be None when validating a parent for a not-yet-inserted Issue.
    """
    if parent is None:
        return ParentResult(status="missing")
    if parent.id is None:
        return ParentResult(status="missing")
    if child is not None and child.id == parent.id:
        return ParentResult(
            status="invalid",
            issue=child,
            error="An issue cannot be its own parent.",
        )
    if require_active:
        if _is_archived(parent) or (child is not None and _is_archived(child)):
            return ParentResult(status="invalid_state", issue=child)
    if parent.parent_issue_id is not None:
        return ParentResult(
            status="invalid",
            issue=child,
            error="A subtask cannot have subtasks.",
        )
    if child is not None and child.id is not None and has_children(session, child.id):
        return ParentResult(
            status="invalid",
            issue=child,
            error="A subtask cannot have subtasks.",
        )
    return None


def set_issue_parent(
    session: Session,
    issue_id: int,
    parent_issue_id: int | None,
    *,
    now: datetime | None = None,
    require_active: bool = True,
) -> ParentResult:
    """Set or clear a child's parent. Depth is 1. Does not commit."""
    child = session.get(Issue, issue_id)
    if child is None:
        return ParentResult(status="missing")
    if parent_issue_id == issue_id:
        return ParentResult(
            status="invalid",
            issue=child,
            error="An issue cannot be its own parent.",
        )

    old_parent_id = child.parent_issue_id
    if old_parent_id == parent_issue_id:
        return ParentResult(status="unchanged", issue=child)

    parent: Issue | None = None
    if parent_issue_id is not None:
        parent = session.get(Issue, parent_issue_id)
        failure = validate_parent_link(
            session, child=child, parent=parent, require_active=require_active
        )
        if failure is not None:
            return failure
    elif require_active and _is_archived(child):
        return ParentResult(status="invalid_state", issue=child)

    old_parent: Issue | None = None
    if old_parent_id is not None:
        old_parent = session.get(Issue, old_parent_id)
        if require_active and old_parent is not None and _is_archived(old_parent):
            return ParentResult(status="invalid_state", issue=child)

    clock = _clock(now)
    child.parent_issue_id = parent_issue_id
    _touch(child, clock)

    if old_parent is not None:
        _touch(old_parent, clock)
        _write_parent_activity(
            session, child=child, parent=old_parent, added=False, clock=clock
        )
    if parent is not None:
        _touch(parent, clock)
        _write_parent_activity(
            session, child=child, parent=parent, added=True, clock=clock
        )

    session.flush()
    return ParentResult(status="updated", issue=child)


def cleanup_deleted_issue_hierarchy(
    session: Session,
    deleted: Issue,
    *,
    now: datetime | None = None,
) -> None:
    """Detach children and notify a surviving parent. Archived survivors allowed."""
    if deleted.id is None:
        return
    clock = _clock(now)
    children = list(
        session.exec(select(Issue).where(Issue.parent_issue_id == deleted.id)).all()
    )
    children.sort(key=lambda issue: (issue.title.casefold(), issue.id or 0))
    for child in children:
        child.parent_issue_id = None
        _touch(child, clock)
        session.add(
            IssueActivity(
                issue_id=child.id,
                event_type=ACTIVITY_PARENT_REMOVED,
                old_value=issue_snapshot(deleted),
                created_at=clock,
            )
        )
    if deleted.parent_issue_id is not None:
        parent = session.get(Issue, deleted.parent_issue_id)
        if parent is not None:
            _touch(parent, clock)
            session.add(
                IssueActivity(
                    issue_id=parent.id,
                    event_type=ACTIVITY_SUBTASK_REMOVED,
                    old_value=issue_snapshot(deleted),
                    created_at=clock,
                )
            )
    session.flush()


def subtask_link_candidates(session: Session, parent_id: int) -> list[Issue]:
    """Active top-level Issues that can become direct children of parent_id."""
    parent = session.get(Issue, parent_id)
    if parent is None or parent.parent_issue_id is not None:
        return []
    occupied = set(
        session.exec(
            select(Issue.parent_issue_id).where(Issue.parent_issue_id.is_not(None))
        ).all()
    )
    issues = list(
        session.exec(
            select(Issue).where(
                Issue.id != parent_id,
                Issue.archived_at.is_(None),
                Issue.parent_issue_id.is_(None),
            )
        ).all()
    )
    candidates = [
        issue
        for issue in issues
        if issue.id is not None and issue.id not in occupied
    ]
    candidates.sort(key=lambda issue: (issue.title.casefold(), issue.id or 0))
    return candidates


def parent_change_candidates(session: Session, child_id: int) -> list[Issue]:
    """Active top-level Issues that can become this child's parent."""
    child = session.get(Issue, child_id)
    if child is None:
        return []
    issues = list(
        session.exec(
            select(Issue).where(
                Issue.id != child_id,
                Issue.archived_at.is_(None),
                Issue.parent_issue_id.is_(None),
            )
        ).all()
    )
    current = child.parent_issue_id
    candidates = [
        issue
        for issue in issues
        if issue.id is not None and issue.id != current
    ]
    candidates.sort(key=lambda issue: (issue.title.casefold(), issue.id or 0))
    return candidates


def relation_target_candidates(session: Session, source_id: int) -> list[Issue]:
    """Active Issues that can be related to source_id."""
    issues = list(
        session.exec(
            select(Issue).where(
                Issue.id != source_id,
                Issue.archived_at.is_(None),
            )
        ).all()
    )
    issues.sort(key=lambda issue: (issue.title.casefold(), issue.id or 0))
    return issues
