"""Tag identity, creation, and issue assignment. Session is injected; caller commits."""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Sequence

from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from trackr.constants import (
    ACTIVITY_TAG_ADDED,
    ACTIVITY_TAG_REMOVED,
    MAX_TAGS_PER_ISSUE,
    TAG_MAX_LENGTH,
    TAG_NORMALIZED_MAX_LENGTH,
)
from trackr.models import Issue, IssueActivity, IssueTag, Tag, utc_now


@dataclass(frozen=True)
class TagResult:
    status: Literal["created", "existing", "invalid"]
    tag: Tag | None = None
    error: str | None = None


@dataclass(frozen=True)
class SetTagsResult:
    status: Literal["updated", "unchanged", "missing", "invalid", "invalid_state"]
    issue: Issue | None = None
    error: str | None = None


def _clock(now: datetime | None) -> datetime:
    return now if now is not None else utc_now()


def _has_control_characters(value: str) -> bool:
    return any(unicodedata.category(char).startswith("C") for char in value)


def validate_tag_name(
    raw: str | None,
) -> tuple[str | None, str | None, str | None]:
    """Return (error, display name, normalized identity)."""
    if raw is None:
        return "Tag name is required.", None, None
    if _has_control_characters(raw):
        return "Tag name cannot contain control characters.", None, None
    display = " ".join(raw.split())
    if not display:
        return "Tag name is required.", None, None
    if len(display) > TAG_MAX_LENGTH:
        return f"Tag name must be {TAG_MAX_LENGTH} characters or fewer.", None, None
    normalized = display.casefold()
    if len(normalized) > TAG_NORMALIZED_MAX_LENGTH:
        return "Tag name is invalid.", None, None
    return None, display, normalized


def create_or_get_tag(session: Session, name: str | None) -> TagResult:
    """Return an existing Tag or create one. Does not commit."""
    error, display, normalized = validate_tag_name(name)
    if error or display is None or normalized is None:
        return TagResult(status="invalid", error=error)

    existing = session.exec(
        select(Tag).where(Tag.normalized_name == normalized)
    ).first()
    if existing is not None:
        return TagResult(status="existing", tag=existing)

    tag = Tag(name=display, normalized_name=normalized)
    try:
        with session.begin_nested():
            session.add(tag)
            session.flush()
    except IntegrityError:
        existing = session.exec(
            select(Tag).where(Tag.normalized_name == normalized)
        ).one()
        return TagResult(status="existing", tag=existing)
    return TagResult(status="created", tag=tag)


def set_issue_tags(
    session: Session,
    issue_id: int,
    tag_ids: Sequence[int],
    *,
    now: datetime | None = None,
) -> SetTagsResult:
    """Replace an issue's tag set. Does not commit."""
    issue = session.get(Issue, issue_id)
    if issue is None:
        return SetTagsResult(status="missing")
    if issue.archived_at is not None:
        return SetTagsResult(status="invalid_state", issue=issue)

    unique_ids = list(dict.fromkeys(tag_ids))
    if len(unique_ids) > MAX_TAGS_PER_ISSUE:
        return SetTagsResult(
            status="invalid",
            issue=issue,
            error=f"An issue can have at most {MAX_TAGS_PER_ISSUE} tags.",
        )

    if unique_ids:
        found = list(session.exec(select(Tag).where(Tag.id.in_(unique_ids))).all())
        if len(found) != len(unique_ids):
            return SetTagsResult(
                status="invalid",
                issue=issue,
                error="One or more tags are invalid.",
            )
        tags_by_id = {tag.id: tag for tag in found if tag.id is not None}
    else:
        tags_by_id = {}

    current_ids = set(
        session.exec(
            select(IssueTag.tag_id).where(IssueTag.issue_id == issue.id)
        ).all()
    )
    desired_ids = set(unique_ids)
    if current_ids == desired_ids:
        return SetTagsResult(status="unchanged", issue=issue)

    added_ids = desired_ids - current_ids
    removed_ids = current_ids - desired_ids
    added_tags = sorted(
        (tags_by_id[tag_id] for tag_id in added_ids),
        key=lambda tag: tag.name.casefold(),
    )
    removed_tags = list(
        session.exec(select(Tag).where(Tag.id.in_(removed_ids))).all()
    ) if removed_ids else []
    removed_tags.sort(key=lambda tag: tag.name.casefold())

    clock = _clock(now)
    if removed_ids:
        session.exec(
            delete(IssueTag).where(
                IssueTag.issue_id == issue.id,
                IssueTag.tag_id.in_(removed_ids),
            )
        )
    for tag in added_tags:
        session.add(IssueTag(issue_id=issue.id, tag_id=tag.id))
    issue.updated_at = clock
    session.add(issue)
    for tag in removed_tags:
        session.add(
            IssueActivity(
                issue_id=issue.id,
                event_type=ACTIVITY_TAG_REMOVED,
                old_value=tag.name,
                created_at=clock,
            )
        )
    for tag in added_tags:
        session.add(
            IssueActivity(
                issue_id=issue.id,
                event_type=ACTIVITY_TAG_ADDED,
                new_value=tag.name,
                created_at=clock,
            )
        )
    session.flush()
    return SetTagsResult(status="updated", issue=issue)
