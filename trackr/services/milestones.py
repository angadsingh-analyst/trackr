"""Milestone lifecycle. Session is injected; caller commits."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal

from sqlmodel import Session

from trackr.constants import (
    MILESTONE_DESCRIPTION_MAX_LENGTH,
    MILESTONE_NAME_MAX_LENGTH,
)
from trackr.models import Milestone, utc_now


@dataclass(frozen=True)
class MilestoneResult:
    status: Literal[
        "created",
        "updated",
        "completed",
        "reopened",
        "unchanged",
        "missing",
        "invalid",
        "invalid_state",
    ]
    milestone: Milestone | None = None
    error: str | None = None


def _clock(now: datetime | None) -> datetime:
    return now if now is not None else utc_now()


def validate_milestone_name(raw: str | None) -> tuple[str | None, str | None]:
    """Return (error, trimmed/collapsed name). Duplicate names are allowed."""
    collapsed = " ".join((raw or "").split())
    if not collapsed:
        return "Name is required.", None
    if len(collapsed) > MILESTONE_NAME_MAX_LENGTH:
        return (
            f"Name must be {MILESTONE_NAME_MAX_LENGTH} characters or fewer.",
            None,
        )
    return None, collapsed


def validate_milestone_description(raw: str | None) -> tuple[str | None, str]:
    """Trim outer whitespace only. Preserve internal spaces and newlines."""
    cleaned = (raw or "").strip()
    if len(cleaned) > MILESTONE_DESCRIPTION_MAX_LENGTH:
        return (
            f"Description must be {MILESTONE_DESCRIPTION_MAX_LENGTH} "
            "characters or fewer.",
            "",
        )
    return None, cleaned


def create_milestone(
    session: Session,
    *,
    name: str,
    description: str = "",
    due_date: date | None = None,
    now: datetime | None = None,
) -> MilestoneResult:
    """Insert an active Milestone. Does not commit."""
    name_error, cleaned_name = validate_milestone_name(name)
    if name_error or cleaned_name is None:
        return MilestoneResult(status="invalid", error=name_error)
    desc_error, cleaned_description = validate_milestone_description(description)
    if desc_error:
        return MilestoneResult(status="invalid", error=desc_error)

    clock = _clock(now)
    milestone = Milestone(
        name=cleaned_name,
        description=cleaned_description,
        due_date=due_date,
        completed_at=None,
        created_at=clock,
        updated_at=clock,
    )
    session.add(milestone)
    session.flush()
    return MilestoneResult(status="created", milestone=milestone)


def update_milestone(
    session: Session,
    milestone_id: int,
    *,
    name: str,
    description: str = "",
    due_date: date | None = None,
    now: datetime | None = None,
) -> MilestoneResult:
    """Edit an active Milestone. Completed milestones are invalid_state."""
    milestone = session.get(Milestone, milestone_id)
    if milestone is None:
        return MilestoneResult(status="missing")
    if milestone.completed_at is not None:
        return MilestoneResult(status="invalid_state", milestone=milestone)

    name_error, cleaned_name = validate_milestone_name(name)
    if name_error or cleaned_name is None:
        return MilestoneResult(status="invalid", error=name_error, milestone=milestone)
    desc_error, cleaned_description = validate_milestone_description(description)
    if desc_error:
        return MilestoneResult(status="invalid", error=desc_error, milestone=milestone)

    if (
        milestone.name == cleaned_name
        and milestone.description == cleaned_description
        and milestone.due_date == due_date
    ):
        return MilestoneResult(status="unchanged", milestone=milestone)

    clock = _clock(now)
    milestone.name = cleaned_name
    milestone.description = cleaned_description
    milestone.due_date = due_date
    milestone.updated_at = clock
    session.add(milestone)
    session.flush()
    return MilestoneResult(status="updated", milestone=milestone)


def complete_milestone(
    session: Session,
    milestone_id: int,
    *,
    now: datetime | None = None,
) -> MilestoneResult:
    """Mark a Milestone completed. Does not mutate assigned Issues."""
    milestone = session.get(Milestone, milestone_id)
    if milestone is None:
        return MilestoneResult(status="missing")
    if milestone.completed_at is not None:
        return MilestoneResult(status="unchanged", milestone=milestone)

    clock = _clock(now)
    milestone.completed_at = clock
    milestone.updated_at = clock
    session.add(milestone)
    session.flush()
    return MilestoneResult(status="completed", milestone=milestone)


def reopen_milestone(
    session: Session,
    milestone_id: int,
    *,
    now: datetime | None = None,
) -> MilestoneResult:
    """Clear completed_at. Assigned Issues remain linked."""
    milestone = session.get(Milestone, milestone_id)
    if milestone is None:
        return MilestoneResult(status="missing")
    if milestone.completed_at is None:
        return MilestoneResult(status="unchanged", milestone=milestone)

    clock = _clock(now)
    milestone.completed_at = None
    milestone.updated_at = clock
    session.add(milestone)
    session.flush()
    return MilestoneResult(status="reopened", milestone=milestone)
