"""Due-date and timeline helpers. No I/O."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import TypedDict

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
    ACTIVITY_PARENT_REMOVED,
    ACTIVITY_PARENT_SET,
    ACTIVITY_RELATION_ADDED,
    ACTIVITY_RELATION_REMOVED,
    ACTIVITY_RESTORED,
    ACTIVITY_SUBTASK_ADDED,
    ACTIVITY_SUBTASK_REMOVED,
    ACTIVITY_TAG_ADDED,
    ACTIVITY_TAG_REMOVED,
    DUE_NONE,
    DUE_OVERDUE,
    DUE_SOON,
    DUE_SOON_DAYS,
    DUE_TODAY,
    DUE_UPCOMING,
    TIMELINE_CATEGORY_ALL,
    TIMELINE_CATEGORY_LIFECYCLE,
    TIMELINE_CATEGORY_METADATA,
    TIMELINE_CATEGORY_PLANNING,
    TIMELINE_CATEGORY_RELATIONSHIPS,
    TIMELINE_CATEGORY_WORKFLOW,
    TIMELINE_EMPTY,
)
from trackr.models import utc_now


class TimelineGroup(TypedDict):
    """One calendar-day bucket of already-serialized activity rows."""

    date_label: str
    events: list[dict]


def calendar_today(today: date | None = None) -> date:
    """Return the injectable calendar day, defaulting to naive-UTC today."""
    if today is not None:
        return today
    return utc_now().date()


def format_calendar_date(value: date | datetime | None) -> str:
    """Cross-platform absolute date. Avoids POSIX-only strftime flags."""
    if value is None:
        return ""
    return f"{value.day} {value.strftime('%b %Y')}"


def format_time_label(value: datetime | None) -> str:
    """12-hour time without POSIX-only padding flags."""
    if value is None:
        return ""
    hour12 = value.hour % 12 or 12
    return f"{hour12}:{value.strftime('%M %p')}"


def parse_iso_date(value: str | None) -> date | None:
    """Parse YYYY-MM-DD. Empty or invalid input returns None."""
    text = (value or "").strip()
    if not text:
        return None
    return date.fromisoformat(text)


def due_date_to_iso(value: date | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()


def format_due_activity_value(value: str | None) -> str:
    """Render a stored ISO due date as a human-readable calendar date."""
    if not value:
        return ""
    try:
        return format_calendar_date(date.fromisoformat(value))
    except ValueError:
        return value


def issue_due_state(
    due_date: date | None,
    status: str,
    archived_at: datetime | None,
    today: date | None = None,
) -> str:
    """Active warning state for an Issue due date. Resolved/archived never warn."""
    if due_date is None:
        return DUE_NONE
    if archived_at is not None or status == "Resolved":
        return DUE_NONE
    day = calendar_today(today)
    if due_date < day:
        return DUE_OVERDUE
    if due_date == day:
        return DUE_TODAY
    if due_date <= day + timedelta(days=DUE_SOON_DAYS):
        return DUE_SOON
    return DUE_UPCOMING


def milestone_due_state(
    due_date: date | None,
    completed_at: datetime | None,
    today: date | None = None,
) -> str:
    """Active warning state for a Milestone due date. Completed never warns."""
    if due_date is None:
        return DUE_NONE
    if completed_at is not None:
        return DUE_NONE
    day = calendar_today(today)
    if due_date < day:
        return DUE_OVERDUE
    if due_date == day:
        return DUE_TODAY
    if due_date <= day + timedelta(days=DUE_SOON_DAYS):
        return DUE_SOON
    return DUE_UPCOMING


def format_due_label(
    due_date: date | None,
    state: str,
) -> str:
    """Issue/Milestone due text. Alarm wording only for active warning states."""
    if due_date is None:
        return ""
    formatted = format_calendar_date(due_date)
    if state == DUE_OVERDUE:
        return f"Overdue · {formatted}"
    if state == DUE_TODAY:
        return f"Due today · {formatted}"
    if state == DUE_SOON:
        return f"Due soon · {formatted}"
    return formatted


def activity_category(event_type: str, field_name: str | None = None) -> str:
    """Map a persisted event to a Timeline category. Unknown types fall back."""
    if event_type == ACTIVITY_CREATED:
        return TIMELINE_CATEGORY_WORKFLOW
    if event_type == ACTIVITY_FIELD_CHANGED and field_name == "status":
        return TIMELINE_CATEGORY_WORKFLOW
    if event_type in {
        ACTIVITY_DUE_DATE_SET,
        ACTIVITY_DUE_DATE_CHANGED,
        ACTIVITY_DUE_DATE_REMOVED,
        ACTIVITY_MILESTONE_ASSIGNED,
        ACTIVITY_MILESTONE_CHANGED,
        ACTIVITY_MILESTONE_REMOVED,
    }:
        return TIMELINE_CATEGORY_PLANNING
    if event_type in {
        ACTIVITY_FIELD_CHANGED,
        ACTIVITY_TAG_ADDED,
        ACTIVITY_TAG_REMOVED,
    }:
        return TIMELINE_CATEGORY_METADATA
    if event_type in {
        ACTIVITY_RELATION_ADDED,
        ACTIVITY_RELATION_REMOVED,
        ACTIVITY_PARENT_SET,
        ACTIVITY_PARENT_REMOVED,
        ACTIVITY_SUBTASK_ADDED,
        ACTIVITY_SUBTASK_REMOVED,
    }:
        return TIMELINE_CATEGORY_RELATIONSHIPS
    if event_type in {ACTIVITY_ARCHIVED, ACTIVITY_RESTORED}:
        return TIMELINE_CATEGORY_LIFECYCLE
    return TIMELINE_CATEGORY_METADATA


def filter_activity_rows(rows: list[dict], category: str) -> list[dict]:
    """Filter already-loaded Timeline rows. All returns the original list."""
    if category in ("", TIMELINE_CATEGORY_ALL):
        return rows
    return [row for row in rows if row.get("category") == category]


def group_activity_rows(rows: list[dict]) -> list[TimelineGroup]:
    """Group newest-first rows by date_group. Preserves incoming event order."""
    groups: list[TimelineGroup] = []
    index: dict[str, TimelineGroup] = {}
    for row in rows:
        label = str(row.get("date_group") or "")
        if label not in index:
            group: TimelineGroup = {"date_label": label, "events": []}
            index[label] = group
            groups.append(group)
        index[label]["events"].append(row)
    return groups


def flatten_timeline_groups(groups: list[TimelineGroup]) -> list[dict]:
    """Turn date groups into a presentational list Reflex can foreach over."""
    rows: list[dict] = []
    for group in groups:
        rows.append(
            {
                "kind": "heading",
                "date_label": group["date_label"],
                "id": 0,
                "event_type": "",
                "field_name": "",
                "field_label": "",
                "summary": "",
                "old_value": "",
                "new_value": "",
                "show_values": False,
                "created_at": "",
                "category": "",
                "date_group": group["date_label"],
                "time_label": "",
            }
        )
        for event in group["events"]:
            rows.append({**event, "kind": "event", "date_label": group["date_label"]})
    return rows


def timeline_empty_text(category: str) -> str:
    return TIMELINE_EMPTY.get(category, TIMELINE_EMPTY[TIMELINE_CATEGORY_ALL])
