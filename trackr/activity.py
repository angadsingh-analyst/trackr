"""Helpers for issue activity diffs and detail-page display rows."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import TypedDict

from trackr.constants import (
    ACTIVITY_ARCHIVED,
    ACTIVITY_CREATED,
    ACTIVITY_FIELD_CHANGED,
    ACTIVITY_FIELD_LABELS,
    ACTIVITY_PARENT_REMOVED,
    ACTIVITY_PARENT_SET,
    ACTIVITY_RELATION_ADDED,
    ACTIVITY_RELATION_REMOVED,
    ACTIVITY_RESTORED,
    ACTIVITY_SUBTASK_ADDED,
    ACTIVITY_SUBTASK_REMOVED,
    ACTIVITY_TAG_ADDED,
    ACTIVITY_TAG_REMOVED,
    RELATION_DISPLAY_LABELS,
    TRACKABLE_FIELDS,
)
from trackr.models import Issue, IssueActivity


class ActivityChange(TypedDict):
    """One field that differed between the persisted Issue and the edit."""

    field_name: str
    old_value: str | None
    new_value: str | None


class ActivityRow(TypedDict):
    """Serializable activity entry for the issue detail page."""

    id: int
    event_type: str
    field_name: str
    field_label: str
    summary: str
    old_value: str
    new_value: str
    show_values: bool
    created_at: str


class DashboardActivityRow(ActivityRow):
    """Global activity feed row with the related issue identity."""

    issue_id: int
    issue_title: str


def changed_fields(issue: Issue, cleaned: dict) -> list[ActivityChange]:
    """Return trackable fields whose persisted value differs from the edit."""
    changes: list[ActivityChange] = []
    for field in TRACKABLE_FIELDS:
        old_value = getattr(issue, field)
        new_value = cleaned[field]
        if old_value != new_value:
            changes.append({
                "field_name": field,
                "old_value": old_value,
                "new_value": new_value,
            })
    return changes


def display_activity_value(field_name: str, value: str | None) -> str:
    """Readable activity value. Empty assignee is Unassigned."""
    if field_name == "assignee":
        return value or "Unassigned"
    return value or ""


def to_activity_row(
    row: IssueActivity,
    format_datetime: Callable[[datetime | None], str],
) -> ActivityRow:
    """Map a database activity row to serializable display fields."""
    field_name = row.field_name or ""
    field_label = ACTIVITY_FIELD_LABELS.get(field_name, field_name)
    if row.event_type == ACTIVITY_CREATED:
        summary = "Issue created"
        show_values = False
        old_display = ""
        new_display = ""
    elif row.event_type == ACTIVITY_ARCHIVED:
        summary = "Issue archived"
        show_values = False
        old_display = ""
        new_display = ""
    elif row.event_type == ACTIVITY_RESTORED:
        summary = "Issue restored"
        show_values = False
        old_display = ""
        new_display = ""
    elif row.event_type == ACTIVITY_TAG_ADDED:
        summary = f"Tag added: {row.new_value or ''}"
        show_values = False
        old_display = ""
        new_display = ""
    elif row.event_type == ACTIVITY_TAG_REMOVED:
        summary = f"Tag removed: {row.old_value or ''}"
        show_values = False
        old_display = ""
        new_display = ""
    elif row.event_type in (ACTIVITY_RELATION_ADDED, ACTIVITY_RELATION_REMOVED):
        label = RELATION_DISPLAY_LABELS.get(field_name, field_name.replace("_", " "))
        snapshot = row.new_value if row.event_type == ACTIVITY_RELATION_ADDED else row.old_value
        verb = "added" if row.event_type == ACTIVITY_RELATION_ADDED else "removed"
        summary = f"Relation {verb}: {label} {snapshot or ''}".rstrip()
        show_values = False
        old_display = ""
        new_display = ""
    elif row.event_type == ACTIVITY_SUBTASK_ADDED:
        summary = f"Subtask added: {row.new_value or ''}"
        show_values = False
        old_display = ""
        new_display = ""
    elif row.event_type == ACTIVITY_SUBTASK_REMOVED:
        summary = f"Subtask removed: {row.old_value or ''}"
        show_values = False
        old_display = ""
        new_display = ""
    elif row.event_type == ACTIVITY_PARENT_SET:
        summary = f"Parent set: {row.new_value or ''}"
        show_values = False
        old_display = ""
        new_display = ""
    elif row.event_type == ACTIVITY_PARENT_REMOVED:
        summary = f"Parent removed: {row.old_value or ''}"
        show_values = False
        old_display = ""
        new_display = ""
    elif row.event_type == ACTIVITY_FIELD_CHANGED and field_name == "description":
        summary = "Description updated"
        show_values = False
        old_display = ""
        new_display = ""
    else:
        summary = f"{field_label} changed" if field_label else "Field changed"
        show_values = True
        old_display = display_activity_value(field_name, row.old_value)
        new_display = display_activity_value(field_name, row.new_value)
    return {
        "id": row.id or 0,
        "event_type": row.event_type,
        "field_name": field_name,
        "field_label": field_label,
        "summary": summary,
        "old_value": old_display,
        "new_value": new_display,
        "show_values": show_values,
        "created_at": format_datetime(row.created_at),
    }
