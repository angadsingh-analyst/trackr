"""Milestone lookups, options, and progress. Session is injected."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import TypedDict

from sqlalchemy import case, func
from sqlmodel import Session, select

from trackr.constants import DUE_SOON_DAYS
from trackr.models import Issue, Milestone
from trackr.planning import (
    format_calendar_date,
    format_due_label,
    issue_due_state,
    milestone_due_state,
)


class MilestoneProgress(TypedDict):
    resolved: int
    total: int
    summary: str


class MilestoneOption(TypedDict):
    id: int
    label: str
    is_completed: bool


class MilestoneIssueRow(TypedDict):
    id: int
    title: str
    status: str
    priority: str
    assignee: str
    due_date: str
    due_label: str
    due_state: str
    is_archived: bool


class MilestoneCardRow(TypedDict):
    id: int
    name: str
    description_excerpt: str
    due_label: str
    due_state: str
    state_label: str
    is_completed: bool
    progress: str
    active_issue_count: int


def milestone_by_id(session: Session, milestone_id: int) -> Milestone | None:
    return session.get(Milestone, milestone_id)


def active_milestones(session: Session) -> list[Milestone]:
    rows = list(
        session.exec(select(Milestone).where(Milestone.completed_at.is_(None))).all()
    )
    return _sort_active(rows)


def all_milestones(session: Session) -> list[Milestone]:
    return list(session.exec(select(Milestone)).all())


def _sort_active(rows: list[Milestone]) -> list[Milestone]:
    rows.sort(
        key=lambda milestone: (
            milestone.due_date is None,
            milestone.due_date or date.max,
            milestone.name.casefold(),
            milestone.id or 0,
        )
    )
    return rows


def milestone_options(session: Session) -> list[MilestoneOption]:
    """Active Milestones for assignment UI, dated first then name."""
    options: list[MilestoneOption] = []
    for milestone in active_milestones(session):
        if milestone.id is None:
            continue
        options.append(
            {
                "id": milestone.id,
                "label": _option_label(milestone),
                "is_completed": False,
            }
        )
    return options


def _option_label(milestone: Milestone) -> str:
    if milestone.due_date is None:
        return milestone.name
    return f"{milestone.name} · {format_calendar_date(milestone.due_date)}"


def _description_excerpt(description: str, limit: int = 120) -> str:
    excerpt = " ".join(description.split())
    if len(excerpt) <= limit:
        return excerpt
    return excerpt[: limit - 1].rstrip() + "…"


def serialize_milestone_card(
    milestone: Milestone, progress: MilestoneProgress, today: date
) -> MilestoneCardRow:
    due_state = milestone_due_state(milestone.due_date, milestone.completed_at, today)
    due_label = format_due_label(milestone.due_date, due_state)
    if not due_label:
        due_label = "No due date"
    return {
        "id": milestone.id or 0,
        "name": milestone.name,
        "description_excerpt": _description_excerpt(milestone.description),
        "due_label": due_label,
        "due_state": due_state,
        "state_label": "Completed" if milestone.completed_at is not None else "Active",
        "is_completed": milestone.completed_at is not None,
        "progress": progress["summary"],
        "active_issue_count": progress["total"],
    }


def milestone_list_rows(
    session: Session, today: date
) -> tuple[list[MilestoneCardRow], list[MilestoneCardRow]]:
    """Active then completed cards with one progress aggregate query."""
    active = active_milestones(session)
    completed = [row for row in all_milestones(session) if row.completed_at is not None]
    completed.sort(key=lambda row: (row.name.casefold(), row.id or 0))
    completed.sort(
        key=lambda row: row.completed_at or datetime.min,
        reverse=True,
    )
    ids = [row.id for row in (*active, *completed) if row.id is not None]
    progress = progress_by_milestone_ids(session, ids)
    active_rows = [
        serialize_milestone_card(row, progress[row.id or 0], today) for row in active
    ]
    completed_rows = [
        serialize_milestone_card(row, progress[row.id or 0], today) for row in completed
    ]
    return active_rows, completed_rows


def completed_option(milestone: Milestone) -> MilestoneOption:
    return {
        "id": milestone.id or 0,
        "label": f"{milestone.name} (Completed)",
        "is_completed": True,
    }


def milestones_by_ids(
    session: Session, milestone_ids: list[int]
) -> dict[int, Milestone]:
    if not milestone_ids:
        return {}
    rows = session.exec(
        select(Milestone).where(Milestone.id.in_(list(set(milestone_ids))))
    ).all()
    return {row.id: row for row in rows if row.id is not None}


def progress_by_milestone_ids(
    session: Session, milestone_ids: list[int]
) -> dict[int, MilestoneProgress]:
    """One aggregate query for active (non-archived) assigned Issues."""
    empty: MilestoneProgress = {
        "resolved": 0,
        "total": 0,
        "summary": "0 of 0 issues resolved",
    }
    result = {milestone_id: dict(empty) for milestone_id in milestone_ids}
    if not milestone_ids:
        return result
    rows = session.exec(
        select(
            Issue.milestone_id,
            func.count(Issue.id),
            func.coalesce(
                func.sum(case((Issue.status == "Resolved", 1), else_=0)),
                0,
            ),
        )
        .where(
            Issue.milestone_id.in_(milestone_ids),
            Issue.archived_at.is_(None),
        )
        .group_by(Issue.milestone_id)
    ).all()
    for milestone_id, total, resolved in rows:
        if milestone_id is None:
            continue
        total_i = int(total or 0)
        resolved_i = int(resolved or 0)
        result[milestone_id] = {
            "resolved": resolved_i,
            "total": total_i,
            "summary": f"{resolved_i} of {total_i} issues resolved",
        }
    return result


def milestone_progress(session: Session, milestone_id: int) -> MilestoneProgress:
    return progress_by_milestone_ids(session, [milestone_id])[milestone_id]


def issues_for_milestone(session: Session, milestone_id: int) -> list[Issue]:
    rows = list(
        session.exec(select(Issue).where(Issue.milestone_id == milestone_id)).all()
    )
    rows.sort(
        key=lambda issue: (
            issue.archived_at is not None,
            issue.title.casefold(),
            issue.id or 0,
        )
    )
    return rows


def milestone_issue_rows(
    issues: list[Issue], today: date
) -> tuple[list[MilestoneIssueRow], list[MilestoneIssueRow]]:
    """Split assigned Issues into active then archived display rows."""
    active: list[MilestoneIssueRow] = []
    archived: list[MilestoneIssueRow] = []
    for issue in issues:
        if issue.id is None:
            continue
        state = issue_due_state(issue.due_date, issue.status, issue.archived_at, today)
        row: MilestoneIssueRow = {
            "id": issue.id,
            "title": issue.title,
            "status": issue.status,
            "priority": issue.priority,
            "assignee": issue.assignee or "Unassigned",
            "due_date": issue.due_date.isoformat() if issue.due_date else "",
            "due_label": format_due_label(issue.due_date, state),
            "due_state": state,
            "is_archived": issue.archived_at is not None,
        }
        if issue.archived_at is not None:
            archived.append(row)
        else:
            active.append(row)
    return active, archived


def next_active_milestone(session: Session) -> Milestone | None:
    """Earliest dated active Milestone, else name order, else None."""
    active = active_milestones(session)
    if not active:
        return None
    dated = [row for row in active if row.due_date is not None]
    if dated:
        dated.sort(key=lambda row: (row.due_date or date.max, row.name.casefold(), row.id or 0))
        return dated[0]
    unnamed = list(active)
    unnamed.sort(key=lambda row: (row.name.casefold(), row.id or 0))
    return unnamed[0]


def dashboard_planning_counts(session: Session, today: date) -> tuple[int, int]:
    """Return (overdue, due_in_next_7) for active unresolved Issues."""
    soon_end = today + timedelta(days=DUE_SOON_DAYS)
    rows = list(
        session.exec(
            select(Issue).where(
                Issue.archived_at.is_(None),
                Issue.status != "Resolved",
                Issue.due_date.is_not(None),
            )
        ).all()
    )
    overdue = 0
    due_soon = 0
    for issue in rows:
        if issue.due_date is None:
            continue
        if issue.due_date < today:
            overdue += 1
        elif issue.due_date <= soon_end:
            due_soon += 1
    return overdue, due_soon


def serialize_milestone_state(milestone: Milestone, today: date) -> str:
    return milestone_due_state(milestone.due_date, milestone.completed_at, today)
