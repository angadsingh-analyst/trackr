"""Canonical Trackr portfolio demo dataset.

Logical issues are deterministic. Timestamps are offsets from an anchor date
at 12:00 UTC. Never imported for I/O.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import NotRequired, TypedDict

from trackr.constants import (
    ACTIVITY_ARCHIVED,
    ACTIVITY_DUE_DATE_CHANGED,
    ACTIVITY_DUE_DATE_SET,
    ACTIVITY_MILESTONE_ASSIGNED,
    ACTIVITY_PARENT_SET,
    ACTIVITY_RELATION_ADDED,
    ACTIVITY_SUBTASK_ADDED,
    ACTIVITY_TAG_ADDED,
    ACTIVITY_TAG_REMOVED,
    CATEGORIES,
    PRIORITIES,
    RELATION_BLOCKS,
    RELATION_DISPLAY_BLOCKED_BY,
    RELATION_DISPLAY_BLOCKS,
    RELATION_DISPLAY_DUPLICATED_BY,
    RELATION_DISPLAY_DUPLICATES,
    RELATION_DISPLAY_RELATES_TO,
    RELATION_DUPLICATES,
    RELATION_RELATES_TO,
    STATUSES,
)

DEMO_DATA_VERSION = "1.4"
ANCHOR_HOUR_UTC = 12
BANNED_TITLE_PHRASES = ("test", "dummy", "crc", "edited", "title only")

DEMO_TAGS: tuple[tuple[int, str], ...] = (
    (1, "Regression"),
    (2, "Customer Reported"),
    (3, "Tech Debt"),
    (4, "Accessibility"),
    (5, "Mobile"),
    (6, "API"),
    (7, "Data Quality"),
)

# 24 associations. Untagged issues: 4, 12, 14, 15, 23, 24, 25, 26, 27.
DEMO_ISSUE_TAGS: tuple[tuple[int, int], ...] = (
    (1, 2),
    (2, 7),
    (3, 5),
    (3, 4),
    (5, 2),
    (6, 6),
    (7, 7),
    (8, 1),
    (9, 5),
    (10, 1),
    (11, 2),
    (13, 7),
    (16, 7),
    (17, 4),
    (18, 3),
    (19, 1),
    (20, 6),
    (20, 1),
    (21, 3),
    (22, 1),
    (28, 6),
    (29, 7),
    (29, 3),
    (30, 3),
)

# child_id, parent_id
DEMO_ISSUE_PARENTS: tuple[tuple[int, int], ...] = (
    (16, 2),
    (26, 2),
    (9, 4),
    (15, 4),
    (8, 23),
)

# id, source_issue_id, target_issue_id, relation_type
DEMO_ISSUE_RELATIONS: tuple[tuple[int, int, int, str], ...] = (
    (1, 11, 27, RELATION_BLOCKS),
    (2, 10, 18, RELATION_BLOCKS),
    (3, 1, 11, RELATION_RELATES_TO),
    (4, 3, 17, RELATION_RELATES_TO),
    (5, 6, 28, RELATION_RELATES_TO),
    (6, 7, 29, RELATION_RELATES_TO),
    (7, 21, 4, RELATION_DUPLICATES),
)

# id, name, description, due_offset_days, completed_offset_days (None = active)
DEMO_MILESTONES: tuple[tuple[int, str, str, int | None, int | None], ...] = (
    (
        1,
        "Export Reliability",
        "Finish the CSV export path so timezone, cancel, and session gaps stop losing files.",
        -7,
        None,
    ),
    (
        2,
        "Mobile & Accessibility",
        "Clear overlapping navigation and clipped analytics labels on compact viewports.",
        13,
        None,
    ),
    (
        3,
        "Data Integrity",
        "Close the backup, import, and midnight-filter gaps that corrupted operational data.",
        -45,
        -20,
    ),
)

# issue_id -> milestone_id. #10 stays unassigned: assignee persistence is not an export story.
DEMO_ISSUE_MILESTONES: dict[int, int] = {
    2: 1,
    11: 1,
    16: 1,
    26: 1,
    27: 1,
    3: 2,
    9: 2,
    17: 2,
    7: 3,
    13: 3,
    29: 3,
}

# issue_id -> due date offset from the anchor calendar day.
DEMO_ISSUE_DUE_DATES: dict[int, int] = {
    1: -7,
    27: -3,
    4: 0,
    19: 3,
    2: 5,
    10: 14,
    13: -60,
    12: -40,
    29: -50,
    30: -14,
}


class ActivityTemplate(TypedDict):
    days: int
    hour: int
    minute: int
    field: str
    old: str | None
    new: str | None
    event_type: NotRequired[str]


class IssueTemplate(TypedDict):
    id: int
    title: str
    description: str
    status: str
    priority: str
    category: str
    assignee: str | None
    created_days: int
    created_hour: int
    created_minute: int
    events: list[ActivityTemplate]


class ActivitySpec(TypedDict):
    at: datetime
    field: str
    old: str | None
    new: str | None
    event_type: NotRequired[str]


class IssueSpec(TypedDict):
    id: int
    title: str
    description: str
    status: str
    priority: str
    category: str
    assignee: str | None
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
    archived_at: datetime | None
    due_date: date | None
    milestone_id: int | None
    events: list[ActivitySpec]


def utc_today() -> date:
    """Current UTC calendar date."""
    return datetime.now(timezone.utc).date()


def parse_anchor_date(value: str | None) -> date:
    """Parse YYYY-MM-DD, today, or None (today UTC)."""
    if value is None or value.strip().lower() == "today":
        return utc_today()
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise ValueError("Invalid anchor date. Use YYYY-MM-DD or today.") from exc


def anchor_datetime(anchor: date) -> datetime:
    """Naive UTC midday used as the dataset origin."""
    return datetime(anchor.year, anchor.month, anchor.day, ANCHOR_HOUR_UTC, 0, 0)


def _resolved_at(status: str, events: list[ActivitySpec]) -> datetime | None:
    last = None
    for event in events:
        if event["field"] != "status":
            continue
        if event["new"] == "Resolved":
            last = event["at"]
        else:
            last = None
    if status == "Resolved":
        return last
    return None


def _updated_at(created: datetime, events: list[ActivitySpec]) -> datetime:
    if events:
        return max(event["at"] for event in events)
    return created


def was_reopened(events: list[ActivitySpec]) -> bool:
    return any(
        event["field"] == "status"
        and event["old"] == "Resolved"
        and event["new"] in ("Open", "In Progress")
        for event in events
    )


def materialize(anchor: date) -> list[IssueSpec]:
    """Build naive UTC IssueSpecs from templates and an anchor date."""
    issues: list[IssueSpec] = []
    for template in DEMO_TEMPLATES:
        created_day = anchor + timedelta(days=template["created_days"])
        created = datetime(
            created_day.year,
            created_day.month,
            created_day.day,
            template["created_hour"],
            template["created_minute"],
            0,
        )
        events: list[ActivitySpec] = []
        archived_at = None
        for event in template["events"]:
            at_day = created.date() + timedelta(days=event["days"])
            event_type = event.get("event_type")
            at = datetime(
                at_day.year,
                at_day.month,
                at_day.day,
                event["hour"],
                event["minute"],
                0,
            )
            spec_event: ActivitySpec = {
                "at": at,
                "field": event["field"],
                "old": event["old"],
                "new": event["new"],
            }
            if event_type:
                spec_event["event_type"] = event_type
            if event_type == ACTIVITY_ARCHIVED:
                archived_at = at
            events.append(spec_event)
        issues.append(
            {
                "id": template["id"],
                "title": template["title"],
                "description": template["description"],
                "status": template["status"],
                "priority": template["priority"],
                "category": template["category"],
                "assignee": template["assignee"],
                "created_at": created,
                "updated_at": _updated_at(created, events),
                "resolved_at": _resolved_at(template["status"], events),
                "archived_at": archived_at,
                "due_date": None,
                "milestone_id": None,
                "events": events,
            }
        )
    _apply_planning(issues, anchor)
    return issues


def _append_planning_event(
    spec: IssueSpec,
    at: datetime,
    event_type: str,
    *,
    old: str | None = None,
    new: str | None = None,
    before_archive: bool = False,
) -> None:
    event: ActivitySpec = {
        "at": at,
        "field": "",
        "old": old,
        "new": new,
        "event_type": event_type,
    }
    if before_archive:
        archive_index = next(
            (
                index
                for index, item in enumerate(spec["events"])
                if item.get("event_type") == ACTIVITY_ARCHIVED
            ),
            None,
        )
        if archive_index is None:
            spec["events"].append(event)
        else:
            spec["events"].insert(archive_index, event)
    else:
        spec["events"].append(event)
    spec["updated_at"] = _updated_at(spec["created_at"], spec["events"])


def _apply_planning(issues: list[IssueSpec], anchor: date) -> None:
    """Attach canonical due dates, milestone FKs, and 10 planning activity rows."""
    by_id = {spec["id"]: spec for spec in issues}
    for issue_id, offset in DEMO_ISSUE_DUE_DATES.items():
        by_id[issue_id]["due_date"] = anchor + timedelta(days=offset)
    for issue_id, milestone_id in DEMO_ISSUE_MILESTONES.items():
        by_id[issue_id]["milestone_id"] = milestone_id

    issue1 = by_id[1]
    last1 = issue1["events"][-1]["at"]
    _append_planning_event(
        issue1,
        last1 + timedelta(minutes=20),
        ACTIVITY_DUE_DATE_SET,
        new=(anchor + timedelta(days=DEMO_ISSUE_DUE_DATES[1])).isoformat(),
    )

    issue27 = by_id[27]
    last27 = issue27["events"][-1]["at"]
    _append_planning_event(
        issue27,
        last27 + timedelta(minutes=10),
        ACTIVITY_DUE_DATE_SET,
        new=(anchor + timedelta(days=DEMO_ISSUE_DUE_DATES[27])).isoformat(),
    )
    _append_planning_event(
        issue27,
        last27 + timedelta(minutes=15),
        ACTIVITY_MILESTONE_ASSIGNED,
        new="Export Reliability",
    )

    issue2 = by_id[2]
    last2 = issue2["events"][-1]["at"]
    _append_planning_event(
        issue2,
        last2 + timedelta(minutes=10),
        ACTIVITY_MILESTONE_ASSIGNED,
        new="Export Reliability",
    )
    _append_planning_event(
        issue2,
        last2 + timedelta(minutes=15),
        ACTIVITY_DUE_DATE_CHANGED,
        old=(anchor + timedelta(days=2)).isoformat(),
        new=(anchor + timedelta(days=DEMO_ISSUE_DUE_DATES[2])).isoformat(),
    )

    issue4 = by_id[4]
    last4 = issue4["events"][-1]["at"]
    _append_planning_event(
        issue4,
        last4 + timedelta(minutes=15),
        ACTIVITY_DUE_DATE_SET,
        new=(anchor + timedelta(days=DEMO_ISSUE_DUE_DATES[4])).isoformat(),
    )

    issue19 = by_id[19]
    last19 = issue19["events"][-1]["at"]
    _append_planning_event(
        issue19,
        last19 + timedelta(minutes=15),
        ACTIVITY_DUE_DATE_SET,
        new=(anchor + timedelta(days=DEMO_ISSUE_DUE_DATES[19])).isoformat(),
    )

    issue3 = by_id[3]
    last3 = issue3["events"][-1]["at"]
    _append_planning_event(
        issue3,
        last3 + timedelta(minutes=20),
        ACTIVITY_MILESTONE_ASSIGNED,
        new="Mobile & Accessibility",
    )

    issue13 = by_id[13]
    last13 = issue13["events"][-1]["at"]
    _append_planning_event(
        issue13,
        last13 + timedelta(minutes=10),
        ACTIVITY_DUE_DATE_SET,
        new=(anchor + timedelta(days=DEMO_ISSUE_DUE_DATES[13])).isoformat(),
    )

    issue29 = by_id[29]
    resolve_at = next(
        event["at"]
        for event in issue29["events"]
        if event["field"] == "status" and event["new"] == "Resolved"
    )
    _append_planning_event(
        issue29,
        resolve_at + timedelta(minutes=20),
        ACTIVITY_MILESTONE_ASSIGNED,
        new="Data Integrity",
        before_archive=True,
    )


def validate_dataset(issues: list[IssueSpec], *, anchor: date | None = None) -> None:
    """Fail if the in-memory dataset is inconsistent. No I/O."""
    ids = [spec["id"] for spec in issues]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate issue IDs")
    titles = [spec["title"] for spec in issues]
    if len(titles) != len(set(titles)):
        raise ValueError("duplicate issue titles")

    horizon = anchor_datetime(anchor) if anchor is not None else None
    for spec in issues:
        if spec["status"] not in STATUSES:
            raise ValueError(f"bad status: {spec['title']}")
        if spec["priority"] not in PRIORITIES:
            raise ValueError(f"bad priority: {spec['title']}")
        if spec["category"] not in CATEGORIES:
            raise ValueError(f"bad category: {spec['title']}")
        lowered = spec["title"].lower()
        for banned in BANNED_TITLE_PHRASES:
            if banned in lowered:
                raise ValueError(f"banned wording in title: {spec['title']}")

        created = spec["created_at"]
        updated = spec["updated_at"]
        resolved = spec["resolved_at"]
        archived = spec["archived_at"]
        if updated < created:
            raise ValueError(f"updated_at before created_at: {spec['title']}")
        if resolved is not None and resolved < created:
            raise ValueError(f"resolved_at before created_at: {spec['title']}")
        if archived is not None:
            if archived < created:
                raise ValueError(f"archived_at before created_at: {spec['title']}")
            if updated < archived:
                raise ValueError(f"updated_at before archived_at: {spec['title']}")
            if horizon is not None and archived > horizon:
                raise ValueError(f"archived_at after anchor: {spec['title']}")
            if not any(
                event.get("event_type") == ACTIVITY_ARCHIVED for event in spec["events"]
            ):
                raise ValueError(f"archived issue missing archive activity: {spec['title']}")
        elif any(event.get("event_type") == ACTIVITY_ARCHIVED for event in spec["events"]):
            raise ValueError(f"archive activity without archived_at: {spec['title']}")
        if spec["status"] == "Resolved":
            if resolved is None:
                raise ValueError(f"resolved issue missing resolved_at: {spec['title']}")
        elif resolved is not None:
            raise ValueError(f"unresolved issue has resolved_at: {spec['title']}")

        reopened = was_reopened(spec["events"])
        if reopened and spec["status"] == "Resolved":
            raise ValueError(f"reopened issue is currently Resolved: {spec['title']}")
        if reopened and resolved is not None:
            raise ValueError(f"reopened issue has resolved_at: {spec['title']}")

        previous = created
        for event in spec["events"]:
            at = event["at"]
            if at < created:
                raise ValueError(f"activity before create: {spec['title']}")
            if at < previous:
                raise ValueError(f"activity out of order: {spec['title']}")
            if at > updated:
                raise ValueError(f"activity after updated_at: {spec['title']}")
            if horizon is not None and at > horizon:
                raise ValueError(f"activity after anchor: {spec['title']}")
            previous = at
        if horizon is not None and created > horizon:
            raise ValueError(f"created_at after anchor: {spec['title']}")
        if horizon is not None and updated > horizon:
            raise ValueError(f"updated_at after anchor: {spec['title']}")

    by_id = {spec["id"]: spec for spec in issues}
    parent_of: dict[int, int] = {}
    for child_id, parent_id in DEMO_ISSUE_PARENTS:
        if child_id not in by_id or parent_id not in by_id:
            raise ValueError("parent link references a missing issue")
        if child_id == parent_id:
            raise ValueError("issue cannot parent itself")
        if child_id in parent_of:
            raise ValueError("issue has more than one parent")
        parent_of[child_id] = parent_id
    parent_ids = {parent_id for _, parent_id in DEMO_ISSUE_PARENTS}
    for child_id, parent_id in DEMO_ISSUE_PARENTS:
        if parent_id in parent_of:
            raise ValueError("parent is itself a subtask")
        if child_id in parent_ids:
            raise ValueError("subtask has its own subtasks")

    seen_relations: set[tuple[int, int, str]] = set()
    seen_rel_ids: set[int] = set()
    for rel_id, source_id, target_id, relation_type in DEMO_ISSUE_RELATIONS:
        if rel_id in seen_rel_ids:
            raise ValueError("duplicate relation id")
        seen_rel_ids.add(rel_id)
        if source_id not in by_id or target_id not in by_id:
            raise ValueError("relation references a missing issue")
        if source_id == target_id:
            raise ValueError("self relation")
        if relation_type == RELATION_RELATES_TO and source_id > target_id:
            raise ValueError("relates_to endpoints are not canonical")
        key = (source_id, target_id, relation_type)
        if key in seen_relations:
            raise ValueError("duplicate relation")
        seen_relations.add(key)

    milestone_ids = {row[0] for row in DEMO_MILESTONES}
    if len(milestone_ids) != len(DEMO_MILESTONES):
        raise ValueError("duplicate milestone IDs")
    if len(DEMO_MILESTONES) != 3:
        raise ValueError("expected three milestones")
    if sum(1 for row in DEMO_MILESTONES if row[4] is None) != 2:
        raise ValueError("expected two active milestones")
    if sum(1 for row in DEMO_MILESTONES if row[4] is not None) != 1:
        raise ValueError("expected one completed milestone")

    for issue_id, milestone_id in DEMO_ISSUE_MILESTONES.items():
        if issue_id not in by_id:
            raise ValueError("milestone assignment references a missing issue")
        if milestone_id not in milestone_ids:
            raise ValueError("milestone assignment references a missing milestone")
    for issue_id in DEMO_ISSUE_DUE_DATES:
        if issue_id not in by_id:
            raise ValueError("due date references a missing issue")
    for spec in issues:
        expected_due = None
        if spec["id"] in DEMO_ISSUE_DUE_DATES and anchor is not None:
            expected_due = anchor + timedelta(days=DEMO_ISSUE_DUE_DATES[spec["id"]])
        elif spec["id"] in DEMO_ISSUE_DUE_DATES:
            expected_due = spec["due_date"]
        if spec["id"] in DEMO_ISSUE_DUE_DATES:
            if spec["due_date"] is None:
                raise ValueError(f"missing due date on issue {spec['id']}")
            if not isinstance(spec["due_date"], date):
                raise ValueError(f"due_date must be a date: {spec['title']}")
            if expected_due is not None and spec["due_date"] != expected_due:
                raise ValueError(f"due date mismatch on issue {spec['id']}")
        elif spec["due_date"] is not None:
            raise ValueError(f"unexpected due date on issue {spec['id']}")
        expected_milestone = DEMO_ISSUE_MILESTONES.get(spec["id"])
        if spec["milestone_id"] != expected_milestone:
            raise ValueError(f"unexpected milestone on issue {spec['id']}")

    planning_events = sum(
        1
        for spec in issues
        for event in spec["events"]
        if event.get("event_type")
        in {
            ACTIVITY_DUE_DATE_SET,
            ACTIVITY_DUE_DATE_CHANGED,
            ACTIVITY_MILESTONE_ASSIGNED,
        }
    )
    if planning_events != 10:
        raise ValueError("expected 10 planning activity rows")


# 30-issue Trackr product workspace. Offsets are relative to the anchor date.
DEMO_TEMPLATES: list[IssueTemplate] = [
    {
        "id": 1,
        "title": 'Safari login session expires unexpectedly',
            "description": (
                "Safari users are signed out after a few minutes even when the "
                "session cookie should still be valid. Expected behaviour is that the "
                "session lasts the configured eight hours."
            ),
        "status": 'Open',
        "priority": 'Critical',
        "category": 'Authentication',
        "assignee": 'Priya Shah',
        "created_days": -2,
        "created_hour": 9,
        "created_minute": 20,
        "events": [
                {
                    "days": 0,
                    "hour": 11,
                    "minute": 5,
                    "field": 'priority',
                    "old": 'High',
                    "new": 'Critical',
                },
                {
                    "days": 0,
                    "hour": 15,
                    "minute": 40,
                    "field": 'assignee',
                    "old": None,
                    "new": 'Priya Shah',
                },
                {
                    "days": 0,
                    "hour": 16,
                    "minute": 0,
                    "field": RELATION_DISPLAY_RELATES_TO,
                    "old": None,
                    "new": "#11 — Session expires during a long-running export",
                    "event_type": ACTIVITY_RELATION_ADDED,
                },
            ],
    },
    {
        "id": 2,
        "title": 'CSV export drops timezone information',
            "description": (
                "Exported timestamps are written without an offset, so importing "
                "workspaces in other regions shift the times. The export should keep "
                "UTC and document the zone."
            ),
        "status": 'In Progress',
        "priority": 'High',
        "category": 'Data',
        "assignee": 'Noah Kim',
        "created_days": -3,
        "created_hour": 14,
        "created_minute": 10,
        "events": [
                {
                    "days": 0,
                    "hour": 16,
                    "minute": 0,
                    "field": 'assignee',
                    "old": None,
                    "new": 'Noah Kim',
                },
                {
                    "days": 1,
                    "hour": 10,
                    "minute": 15,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
                {
                    "days": 1,
                    "hour": 11,
                    "minute": 0,
                    "field": "",
                    "old": None,
                    "new": "#16 — CSV export mishandles multiline descriptions",
                    "event_type": ACTIVITY_SUBTASK_ADDED,
                },
            ],
    },
    {
        "id": 3,
        "title": 'Mobile navigation overlaps page headings',
            "description": (
                "On viewports near 390px the compact nav covers the first heading on "
                "Dashboard and Issues. The content should clear the bar."
            ),
        "status": 'Open',
        "priority": 'Medium',
        "category": 'Frontend',
        "assignee": 'Jordan Lee',
        "created_days": -4,
        "created_hour": 8,
        "created_minute": 45,
        "events": [
                {
                    "days": 0,
                    "hour": 13,
                    "minute": 20,
                    "field": 'assignee',
                    "old": None,
                    "new": 'Jordan Lee',
                },
            ],
    },
    {
        "id": 4,
        "title": 'Dashboard query slows with large datasets',
            "description": (
                "The operational overview takes several seconds once a workspace "
                "holds a few thousand issues. The page should stay responsive while "
                "the summary loads."
            ),
        "status": 'In Progress',
        "priority": 'High',
        "category": 'Performance',
        "assignee": 'Elena Rossi',
        "created_days": -6,
        "created_hour": 11,
        "created_minute": 30,
        "events": [
                {
                    "days": 0,
                    "hour": 15,
                    "minute": 0,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
                {
                    "days": 1,
                    "hour": 9,
                    "minute": 45,
                    "field": 'priority',
                    "old": 'Medium',
                    "new": 'High',
                },
                {
                    "days": 2,
                    "hour": 10,
                    "minute": 0,
                    "field": RELATION_DISPLAY_DUPLICATED_BY,
                    "old": None,
                    "new": "#21 — Slow query when filtering large issue sets",
                    "event_type": ACTIVITY_RELATION_ADDED,
                },
            ],
    },
    {
        "id": 5,
        "title": 'Password reset email arrives late',
            "description": (
                "Some reset messages take more than ten minutes to arrive, and users "
                "request a second email. Delivery should complete within a minute "
                "under normal load."
            ),
        "status": 'Open',
        "priority": 'High',
        "category": 'Authentication',
        "assignee": None,
        "created_days": -7,
        "created_hour": 17,
        "created_minute": 5,
        "events": [],
    },
    {
        "id": 6,
        "title": 'API validation returns an unhelpful error body',
            "description": (
                "Failed writes only return a generic message, which hides the field "
                "that failed. The response should name the invalid field."
            ),
        "status": 'In Progress',
        "priority": 'Medium',
        "category": 'Backend',
        "assignee": 'Elena Rossi',
        "created_days": -37,
        "created_hour": 10,
        "created_minute": 0,
        "events": [
                {
                    "days": 1,
                    "hour": 11,
                    "minute": 20,
                    "field": 'assignee',
                    "old": None,
                    "new": 'Elena Rossi',
                },
                {
                    "days": 3,
                    "hour": 14,
                    "minute": 10,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
                {
                    "days": 6,
                    "hour": 9,
                    "minute": 30,
                    "field": 'description',
                    "old": 'short',
                    "new": 'updated',
                },
            ],
    },
    {
        "id": 7,
        "title": 'Bulk import rejects valid UTF-8 characters',
            "description": (
                "Rows containing accented names fail with an encoding error even "
                "though the file is valid UTF-8. The importer should accept the same "
                "characters the UI already stores."
            ),
        "status": 'Open',
        "priority": 'Medium',
        "category": 'Data',
        "assignee": 'Marcus Chen',
        "created_days": -43,
        "created_hour": 9,
        "created_minute": 10,
        "events": [
                {
                    "days": 1,
                    "hour": 10,
                    "minute": 0,
                    "field": 'assignee',
                    "old": None,
                    "new": 'Marcus Chen',
                },
            ],
    },
    {
        "id": 8,
        "title": 'Search results duplicate after a filter change',
            "description": (
                "Changing Status and then Priority lists the same issue twice until "
                "the page is refreshed. Results should stay unique."
            ),
        "status": 'Open',
        "priority": 'Low',
        "category": 'Backend',
        "assignee": None,
        "created_days": -12,
        "created_hour": 13,
        "created_minute": 40,
        "events": [
                {
                    "days": 0,
                    "hour": 14,
                    "minute": 10,
                    "field": "",
                    "old": None,
                    "new": "Tech Debt",
                    "event_type": ACTIVITY_TAG_ADDED,
                },
                {
                    "days": 0,
                    "hour": 16,
                    "minute": 20,
                    "field": "",
                    "old": "Tech Debt",
                    "new": None,
                    "event_type": ACTIVITY_TAG_REMOVED,
                },
                {
                    "days": 1,
                    "hour": 9,
                    "minute": 45,
                    "field": "",
                    "old": None,
                    "new": "Regression",
                    "event_type": ACTIVITY_TAG_ADDED,
                },
            ],
    },
    {
        "id": 9,
        "title": 'Analytics labels clip on tablet displays',
            "description": (
                "Category names on the distribution chart are truncated around 768px. "
                "Every label should remain readable without a hover."
            ),
        "status": 'In Progress',
        "priority": 'Medium',
        "category": 'Frontend',
        "assignee": 'Sofia Martin',
        "created_days": -13,
        "created_hour": 16,
        "created_minute": 25,
        "events": [
                {
                    "days": 1,
                    "hour": 9,
                    "minute": 15,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
            ],
    },
    {
        "id": 10,
        "title": 'Assignee is not persisted after edit',
            "description": (
                "Saving an issue with a new assignee briefly shows the name, then "
                "reloads as Unassigned. The stored row should keep the submitted "
                "value."
            ),
        "status": 'In Progress',
        "priority": 'Critical',
        "category": 'Backend',
        "assignee": 'Priya Shah',
        "created_days": -14,
        "created_hour": 8,
        "created_minute": 50,
        "events": [
                {
                    "days": 0,
                    "hour": 12,
                    "minute": 0,
                    "field": 'priority',
                    "old": 'High',
                    "new": 'Critical',
                },
                {
                    "days": 1,
                    "hour": 10,
                    "minute": 30,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
                {
                    "days": 1,
                    "hour": 11,
                    "minute": 15,
                    "field": "",
                    "old": None,
                    "new": "Regression",
                    "event_type": ACTIVITY_TAG_ADDED,
                },
            ],
    },
    {
        "id": 11,
        "title": 'Session expires during a long-running export',
            "description": (
                "Exports that take more than a few minutes fail with a sign-in prompt "
                "and no file. The download should finish or resume after "
                "re-authentication."
            ),
        "status": 'Open',
        "priority": 'Critical',
        "category": 'Authentication',
        "assignee": 'Noah Kim',
        "created_days": -25,
        "created_hour": 15,
        "created_minute": 10,
        "events": [
                {
                    "days": 1,
                    "hour": 9,
                    "minute": 0,
                    "field": 'priority',
                    "old": 'High',
                    "new": 'Critical',
                },
                {
                    "days": 16,
                    "hour": 14,
                    "minute": 30,
                    "field": RELATION_DISPLAY_BLOCKS,
                    "old": None,
                    "new": "#27 — Long-running export cancelled mid-stream",
                    "event_type": ACTIVITY_RELATION_ADDED,
                },
                {
                    "days": 23,
                    "hour": 16,
                    "minute": 0,
                    "field": RELATION_DISPLAY_RELATES_TO,
                    "old": None,
                    "new": "#1 — Safari login session expires unexpectedly",
                    "event_type": ACTIVITY_RELATION_ADDED,
                },
            ],
    },
    {
        "id": 12,
        "title": 'Notification preferences fail to persist',
            "description": (
                "Digest frequency reverts to the default after a refresh. The saved "
                "choice should remain after reload."
            ),
        "status": 'Resolved',
        "priority": 'Low',
        "category": 'Frontend',
        "assignee": 'Jordan Lee',
        "created_days": -20,
        "created_hour": 11,
        "created_minute": 0,
        "events": [
                {
                    "days": 1,
                    "hour": 10,
                    "minute": 20,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
                {
                    "days": 7,
                    "hour": 14,
                    "minute": 45,
                    "field": 'status',
                    "old": 'In Progress',
                    "new": 'Resolved',
                },
            ],
    },
    {
        "id": 13,
        "title": 'Date filters exclude records at midnight',
            "description": (
                "Choosing a single calendar day drops rows timestamped 00:00 UTC. The "
                "range should be inclusive of the start of the day."
            ),
        "status": 'Resolved',
        "priority": 'Medium',
        "category": 'Data',
        "assignee": 'Marcus Chen',
        "created_days": -33,
        "created_hour": 9,
        "created_minute": 35,
        "events": [
                {
                    "days": 1,
                    "hour": 16,
                    "minute": 10,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
                {
                    "days": 5,
                    "hour": 16,
                    "minute": 10,
                    "field": 'status',
                    "old": 'In Progress',
                    "new": 'Resolved',
                },
            ],
    },
    {
        "id": 14,
        "title": 'Authentication redirect loops after logout',
            "description": (
                "Signing out and immediately opening a protected URL bounces between "
                "login and the previous page. Logout should clear the return path."
            ),
        "status": 'Resolved',
        "priority": 'Critical',
        "category": 'Authentication',
        "assignee": 'Priya Shah',
        "created_days": -48,
        "created_hour": 8,
        "created_minute": 15,
        "events": [
                {
                    "days": 0,
                    "hour": 10,
                    "minute": 0,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
                {
                    "days": 1,
                    "hour": 12,
                    "minute": 40,
                    "field": 'status',
                    "old": 'In Progress',
                    "new": 'Resolved',
                },
            ],
    },
    {
        "id": 15,
        "title": 'Dashboard metrics fail to refresh after an update',
            "description": (
                "Creating or resolving an issue leaves the KPI strip stale until a "
                "full reload. The overview should reflect the latest counts."
            ),
        "status": 'Resolved',
        "priority": 'High',
        "category": 'Frontend',
        "assignee": 'Sofia Martin',
        "created_days": -56,
        "created_hour": 12,
        "created_minute": 5,
        "events": [
                {
                    "days": 1,
                    "hour": 9,
                    "minute": 30,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
                {
                    "days": 2,
                    "hour": 17,
                    "minute": 10,
                    "field": 'status',
                    "old": 'In Progress',
                    "new": 'Resolved',
                },
            ],
    },
    {
        "id": 16,
        "title": 'CSV export mishandles multiline descriptions',
            "description": (
                "Descriptions that contain line breaks split across extra rows in "
                "spreadsheet apps. Newlines should stay inside a quoted cell."
            ),
        "status": 'Resolved',
        "priority": 'Medium',
        "category": 'Data',
        "assignee": 'Noah Kim',
        "created_days": -68,
        "created_hour": 10,
        "created_minute": 50,
        "events": [
                {
                    "days": 0,
                    "hour": 16,
                    "minute": 20,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
                {
                    "days": 5,
                    "hour": 15,
                    "minute": 5,
                    "field": 'status',
                    "old": 'In Progress',
                    "new": 'Resolved',
                },
                {
                    "days": 66,
                    "hour": 11,
                    "minute": 0,
                    "field": "",
                    "old": None,
                    "new": "#2 — CSV export drops timezone information",
                    "event_type": ACTIVITY_PARENT_SET,
                },
            ],
    },
    {
        "id": 17,
        "title": 'Issue table overflows on narrow displays',
            "description": (
                "Below 480px the issues table extends the page horizontally. The "
                "table should scroll inside its card instead."
            ),
        "status": 'Open',
        "priority": 'Medium',
        "category": 'Frontend',
        "assignee": 'Jordan Lee',
        "created_days": -14,
        "created_hour": 14,
        "created_minute": 0,
        "events": [
                {
                    "days": 1,
                    "hour": 9,
                    "minute": 40,
                    "field": 'category',
                    "old": 'General',
                    "new": 'Frontend',
                },
            ],
    },
    {
        "id": 18,
        "title": 'Resolved issues remain in the active workload',
            "description": (
                "Assignee workload still counts issues after they are marked "
                "Resolved. Only Open and In Progress items should appear."
            ),
        "status": 'Resolved',
        "priority": 'High',
        "category": 'Backend',
        "assignee": 'Elena Rossi',
        "created_days": -88,
        "created_hour": 9,
        "created_minute": 25,
        "events": [
                {
                    "days": 1,
                    "hour": 11,
                    "minute": 0,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
                {
                    "days": 2,
                    "hour": 16,
                    "minute": 30,
                    "field": 'status',
                    "old": 'In Progress',
                    "new": 'Resolved',
                },
            ],
    },
    {
        "id": 19,
        "title": 'Category filter resets after navigation',
            "description": (
                "Selecting a category and opening an issue returns to All on the "
                "list. The filter should survive the detail round-trip."
            ),
        "status": 'In Progress',
        "priority": 'Low',
        "category": 'Frontend',
        "assignee": 'Sofia Martin',
        "created_days": -1,
        "created_hour": 9,
        "created_minute": 10,
        "events": [
                {
                    "days": 0,
                    "hour": 11,
                    "minute": 45,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
            ],
    },
    {
        "id": 20,
        "title": 'API retries create duplicate records',
            "description": (
                "A timed-out create followed by a client retry inserts two issues "
                "with the same title. The endpoint should be idempotent for a short "
                "window."
            ),
        "status": 'Resolved',
        "priority": 'Critical',
        "category": 'Backend',
        "assignee": 'Marcus Chen',
        "created_days": -41,
        "created_hour": 8,
        "created_minute": 20,
        "events": [
                {
                    "days": 0,
                    "hour": 13,
                    "minute": 0,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
                {
                    "days": 0,
                    "hour": 15,
                    "minute": 30,
                    "field": "",
                    "old": None,
                    "new": "API",
                    "event_type": ACTIVITY_TAG_ADDED,
                },
                {
                    "days": 1,
                    "hour": 18,
                    "minute": 15,
                    "field": 'status',
                    "old": 'In Progress',
                    "new": 'Resolved',
                },
            ],
    },
    {
        "id": 21,
        "title": 'Slow query when filtering large issue sets',
            "description": (
                "Combined search and priority filters time out above a few thousand "
                "rows. The query should use the existing indexes and return within a "
                "second."
            ),
        "status": 'Resolved',
        "priority": 'High',
        "category": 'Performance',
        "assignee": 'Elena Rossi',
        "created_days": -74,
        "created_hour": 15,
        "created_minute": 40,
        "events": [
                {
                    "days": 1,
                    "hour": 10,
                    "minute": 0,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
                {
                    "days": 4,
                    "hour": 14,
                    "minute": 0,
                    "field": 'status',
                    "old": 'In Progress',
                    "new": 'Resolved',
                },
                {
                    "days": 70,
                    "hour": 10,
                    "minute": 0,
                    "field": RELATION_DISPLAY_DUPLICATES,
                    "old": None,
                    "new": "#4 — Dashboard query slows with large datasets",
                    "event_type": ACTIVITY_RELATION_ADDED,
                },
            ],
    },
    {
        "id": 22,
        "title": 'Incorrect status shown after browser refresh',
            "description": (
                "A quick status change looks correct until refresh, then the previous "
                "value returns. The detail page should read the persisted status."
            ),
        "status": 'Resolved',
        "priority": 'Medium',
        "category": 'Frontend',
        "assignee": 'Jordan Lee',
        "created_days": -96,
        "created_hour": 9,
        "created_minute": 5,
        "events": [
                {
                    "days": 5,
                    "hour": 14,
                    "minute": 50,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'Resolved',
                },
            ],
    },
    {
        "id": 23,
        "title": 'Search ignores description matches',
            "description": (
                "Queries that appear only in the description return no rows. Title "
                "and description should both be searched."
            ),
        "status": 'Open',
        "priority": 'Medium',
        "category": 'Backend',
        "assignee": 'Noah Kim',
        "created_days": -20,
        "created_hour": 10,
        "created_minute": 30,
        "events": [
                {
                    "days": 0,
                    "hour": 16,
                    "minute": 0,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
                {
                    "days": 1,
                    "hour": 11,
                    "minute": 40,
                    "field": 'status',
                    "old": 'In Progress',
                    "new": 'Resolved',
                },
                {
                    "days": 14,
                    "hour": 9,
                    "minute": 20,
                    "field": 'status',
                    "old": 'Resolved',
                    "new": 'Open',
                },
            ],
    },
    {
        "id": 24,
        "title": 'Activity history displays events out of order',
            "description": (
                "On some issues a later field change appears above a newer status "
                "change. The timeline should stay newest-first."
            ),
        "status": 'Open',
        "priority": 'Low',
        "category": 'Backend',
        "assignee": None,
        "created_days": -5,
        "created_hour": 13,
        "created_minute": 15,
        "events": [],
    },
    {
        "id": 25,
        "title": 'Form validation accepts a whitespace-only title',
            "description": (
                "Submitting spaces for the title creates an issue with a blank "
                "heading. Titles should require a non-empty trimmed value."
            ),
        "status": 'Resolved',
        "priority": 'Low',
        "category": 'General',
        "assignee": 'Sofia Martin',
        "created_days": -102,
        "created_hour": 8,
        "created_minute": 40,
        "events": [
                {
                    "days": 7,
                    "hour": 10,
                    "minute": 40,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'Resolved',
                },
            ],
    },
    {
        "id": 26,
        "title": 'Export remains enabled when the list is empty',
            "description": (
                "After filters match nothing, Export CSV still looks clickable. The "
                "action should disable when there are zero rows."
            ),
        "status": 'In Progress',
        "priority": 'Low',
        "category": 'Frontend',
        "assignee": None,
        "created_days": -15,
        "created_hour": 12,
        "created_minute": 20,
        "events": [
                {
                    "days": 2,
                    "hour": 10,
                    "minute": 5,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
            ],
    },
    {
        "id": 27,
        "title": 'Long-running export cancelled mid-stream',
            "description": (
                "Cancelling a large export left a partial file and a Resolved status "
                "even though the user asked to retry. The issue was reopened so the "
                "export can be finished cleanly."
            ),
        "status": 'Open',
        "priority": 'Medium',
        "category": 'Performance',
        "assignee": 'Priya Shah',
        "created_days": -19,
        "created_hour": 9,
        "created_minute": 0,
        "events": [
                {
                    "days": 0,
                    "hour": 15,
                    "minute": 30,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
                {
                    "days": 2,
                    "hour": 12,
                    "minute": 10,
                    "field": 'status',
                    "old": 'In Progress',
                    "new": 'Resolved',
                },
                {
                    "days": 10,
                    "hour": 14,
                    "minute": 25,
                    "field": 'status',
                    "old": 'Resolved',
                    "new": 'Open',
                },
                {
                    "days": 10,
                    "hour": 14,
                    "minute": 30,
                    "field": RELATION_DISPLAY_BLOCKED_BY,
                    "old": None,
                    "new": "#11 — Session expires during a long-running export",
                    "event_type": ACTIVITY_RELATION_ADDED,
                },
            ],
    },
    {
        "id": 28,
        "title": 'Webhook signature rejected after key rotation',
            "description": (
                "Inbound webhooks started failing after a signing-key rotation. The "
                "issue was resolved once, then reopened when a second endpoint still "
                "used the previous key."
            ),
        "status": 'In Progress',
        "priority": 'High',
        "category": 'Backend',
        "assignee": 'Marcus Chen',
        "created_days": -42,
        "created_hour": 10,
        "created_minute": 15,
        "events": [
                {
                    "days": 1,
                    "hour": 9,
                    "minute": 40,
                    "field": 'status',
                    "old": 'Open',
                    "new": 'In Progress',
                },
                {
                    "days": 3,
                    "hour": 16,
                    "minute": 5,
                    "field": 'status',
                    "old": 'In Progress',
                    "new": 'Resolved',
                },
                {
                    "days": 36,
                    "hour": 11,
                    "minute": 50,
                    "field": 'status',
                    "old": 'Resolved',
                    "new": 'In Progress',
                },
            ],
    },
    {
        "id": 29,
        "title": "Nightly backup skipped stale WAL segments",
        "description": (
            "The backup worker ignored WAL files older than the retention window "
            "and left restore points incomplete. After tightening the cutoff and "
            "verifying a full restore, the job completed on schedule."
        ),
        "status": "Resolved",
        "priority": "High",
        "category": "Data",
        "assignee": "Noah Kim",
        "created_days": -153,
        "created_hour": 10,
        "created_minute": 15,
        "events": [
            {
                "days": 1,
                "hour": 9,
                "minute": 40,
                "field": "status",
                "old": "Open",
                "new": "In Progress",
            },
            {
                "days": 4,
                "hour": 16,
                "minute": 20,
                "field": "status",
                "old": "In Progress",
                "new": "Resolved",
            },
            {
                "days": 18,
                "hour": 11,
                "minute": 5,
                "field": "",
                "old": None,
                "new": None,
                "event_type": "archived",
            },
        ],
    },
    {
        "id": 30,
        "title": "Orphan checkout flag still gates unused staging path",
        "description": (
            "A completed pricing experiment left a feature flag enabled on staging. "
            "Checkout still branches on the unused toggle, which confuses anyone "
            "reading the payment flow."
        ),
        "status": "Open",
        "priority": "Low",
        "category": "Frontend",
        "assignee": None,
        "created_days": -121,
        "created_hour": 13,
        "created_minute": 40,
        "events": [
            {
                "days": 12,
                "hour": 10,
                "minute": 0,
                "field": "",
                "old": None,
                "new": None,
                "event_type": "archived",
            },
        ],
    },
]
