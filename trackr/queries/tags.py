"""Tag listing and batch loading. No I/O beyond the injected session."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from sqlmodel import Session, select

from trackr.models import IssueTag, Tag


def list_tags(session: Session) -> list[Tag]:
    """All workspace tags, sorted by display name casefold."""
    tags = list(session.exec(select(Tag)).all())
    tags.sort(key=lambda tag: tag.name.casefold())
    return tags


def tags_by_issue_ids(
    session: Session, issue_ids: Sequence[int]
) -> dict[int, list[Tag]]:
    """One join query grouped by issue id. Missing ids map to []."""
    grouped: dict[int, list[Tag]] = {issue_id: [] for issue_id in issue_ids}
    if not issue_ids:
        return grouped
    rows = session.exec(
        select(IssueTag.issue_id, Tag)
        .join(Tag, Tag.id == IssueTag.tag_id)
        .where(IssueTag.issue_id.in_(list(issue_ids)))
    ).all()
    found: dict[int, list[Tag]] = defaultdict(list)
    for issue_id, tag in rows:
        found[issue_id].append(tag)
    for issue_id, tags in found.items():
        tags.sort(key=lambda tag: tag.name.casefold())
        grouped[issue_id] = tags
    return grouped
