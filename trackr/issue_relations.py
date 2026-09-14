"""Direction, canonicalization, and snapshots for issue relations.

Components must not invert relation types; use these helpers instead.
"""

from __future__ import annotations

from trackr.constants import (
    RELATION_BLOCKS,
    RELATION_DISPLAY_BLOCKED_BY,
    RELATION_DISPLAY_BLOCKS,
    RELATION_DISPLAY_DUPLICATED_BY,
    RELATION_DISPLAY_DUPLICATES,
    RELATION_DISPLAY_RELATES_TO,
    RELATION_DUPLICATES,
    RELATION_RELATES_TO,
    RELATION_TYPES,
)
from trackr.models import Issue


def issue_snapshot(issue: Issue) -> str:
    """Human-readable identity that survives later deletion of the Issue."""
    return f"#{issue.id} — {issue.title}"


def canonicalize_relation_endpoints(
    source_issue_id: int,
    target_issue_id: int,
    relation_type: str,
) -> tuple[int, int]:
    """Return stored source/target. Only relates_to is ordered by id."""
    if relation_type == RELATION_RELATES_TO:
        return min(source_issue_id, target_issue_id), max(
            source_issue_id, target_issue_id
        )
    return source_issue_id, target_issue_id


def relation_display_key(
    relation_type: str,
    *,
    viewer_is_source: bool,
) -> str:
    """Side-specific semantic key stored on activity and used for grouping."""
    if relation_type == RELATION_BLOCKS:
        return (
            RELATION_DISPLAY_BLOCKS
            if viewer_is_source
            else RELATION_DISPLAY_BLOCKED_BY
        )
    if relation_type == RELATION_DUPLICATES:
        return (
            RELATION_DISPLAY_DUPLICATES
            if viewer_is_source
            else RELATION_DISPLAY_DUPLICATED_BY
        )
    return RELATION_DISPLAY_RELATES_TO


def is_relation_type(value: str) -> bool:
    return value in RELATION_TYPES
