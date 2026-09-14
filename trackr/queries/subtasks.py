"""Parent and direct-subtask lookups. Session is injected."""

from __future__ import annotations

from typing import TypedDict

from sqlmodel import Session, select

from trackr.models import Issue


class ParentRow(TypedDict):
    """Parent Issue shown on a child Detail page."""

    id: int
    title: str
    is_archived: bool


class SubtaskRow(TypedDict):
    """Direct child Issue shown on a parent Detail page."""

    id: int
    title: str
    status: str
    priority: str
    assignee: str
    is_archived: bool


class SubtaskProgress(TypedDict):
    """Active-child resolution counts for a parent."""

    resolved: int
    total: int
    summary: str


def parent_for_issue(session: Session, child: Issue) -> ParentRow | None:
    """Return the parent row, or None if the Issue is top-level or missing parent."""
    if child.parent_issue_id is None:
        return None
    parent = session.get(Issue, child.parent_issue_id)
    if parent is None or parent.id is None:
        return None
    return {
        "id": parent.id,
        "title": parent.title,
        "is_archived": parent.archived_at is not None,
    }


def subtasks_for_issue(session: Session, parent_id: int) -> list[SubtaskRow]:
    """Direct children of parent_id, including archived, ordered by title."""
    children = list(
        session.exec(select(Issue).where(Issue.parent_issue_id == parent_id)).all()
    )
    children.sort(key=lambda issue: (issue.title.casefold(), issue.id or 0))
    rows: list[SubtaskRow] = []
    for child in children:
        if child.id is None:
            continue
        rows.append(
            {
                "id": child.id,
                "title": child.title,
                "status": child.status,
                "priority": child.priority,
                "assignee": child.assignee or "Unassigned",
                "is_archived": child.archived_at is not None,
            }
        )
    return rows


def subtask_progress(children: list[SubtaskRow]) -> SubtaskProgress:
    """Count resolved among active direct children only."""
    active = [child for child in children if not child["is_archived"]]
    total = len(active)
    resolved = sum(1 for child in active if child["status"] == "Resolved")
    if total == 0:
        summary = "0 of 0 subtasks resolved"
    else:
        summary = f"{resolved} of {total} subtasks resolved"
    return {"resolved": resolved, "total": total, "summary": summary}


def has_children(session: Session, issue_id: int) -> bool:
    """True if any Issue lists issue_id as parent."""
    found = session.exec(
        select(Issue.id).where(Issue.parent_issue_id == issue_id).limit(1)
    ).first()
    return found is not None
