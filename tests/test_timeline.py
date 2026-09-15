"""Timeline grouping, categories, filters, and planning summaries."""

from datetime import datetime

from trackr.activity import to_activity_row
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
    TIMELINE_CATEGORY_LIFECYCLE,
    TIMELINE_CATEGORY_METADATA,
    TIMELINE_CATEGORY_PLANNING,
    TIMELINE_CATEGORY_RELATIONSHIPS,
    TIMELINE_CATEGORY_WORKFLOW,
    TIMELINE_EMPTY,
)
from trackr.models import IssueActivity
from trackr.planning import (
    activity_category,
    filter_activity_rows,
    flatten_timeline_groups,
    format_time_label,
    group_activity_rows,
    timeline_empty_text,
)

CLOCK = datetime(2026, 9, 14, 10, 42, 0)
EARLIER = datetime(2026, 9, 13, 9, 30, 0)


def _stamp(value):
    return "14 Sep 2026, 10:42 AM"


def _row(**kwargs) -> IssueActivity:
    payload = {
        "id": 1,
        "issue_id": 1,
        "event_type": ACTIVITY_CREATED,
        "created_at": CLOCK,
    }
    payload.update(kwargs)
    return IssueActivity(**payload)


def test_category_mapping_for_known_events():
    assert activity_category(ACTIVITY_CREATED) == TIMELINE_CATEGORY_WORKFLOW
    assert (
        activity_category(ACTIVITY_FIELD_CHANGED, "status")
        == TIMELINE_CATEGORY_WORKFLOW
    )
    for event in (
        ACTIVITY_DUE_DATE_SET,
        ACTIVITY_DUE_DATE_CHANGED,
        ACTIVITY_DUE_DATE_REMOVED,
        ACTIVITY_MILESTONE_ASSIGNED,
        ACTIVITY_MILESTONE_CHANGED,
        ACTIVITY_MILESTONE_REMOVED,
    ):
        assert activity_category(event) == TIMELINE_CATEGORY_PLANNING
    assert activity_category(ACTIVITY_FIELD_CHANGED, "title") == TIMELINE_CATEGORY_METADATA
    assert activity_category(ACTIVITY_TAG_ADDED) == TIMELINE_CATEGORY_METADATA
    assert activity_category(ACTIVITY_TAG_REMOVED) == TIMELINE_CATEGORY_METADATA
    for event in (
        ACTIVITY_RELATION_ADDED,
        ACTIVITY_RELATION_REMOVED,
        ACTIVITY_PARENT_SET,
        ACTIVITY_PARENT_REMOVED,
        ACTIVITY_SUBTASK_ADDED,
        ACTIVITY_SUBTASK_REMOVED,
    ):
        assert activity_category(event) == TIMELINE_CATEGORY_RELATIONSHIPS
    assert activity_category(ACTIVITY_ARCHIVED) == TIMELINE_CATEGORY_LIFECYCLE
    assert activity_category(ACTIVITY_RESTORED) == TIMELINE_CATEGORY_LIFECYCLE
    assert activity_category("future_event") == TIMELINE_CATEGORY_METADATA


def test_planning_summaries_use_snapshots_not_ids():
    due_set = to_activity_row(
        _row(event_type=ACTIVITY_DUE_DATE_SET, new_value="2026-09-20"),
        _stamp,
    )
    assert due_set["summary"] == "Due date set: 20 Sep 2026"
    assert due_set["show_values"] is False
    due_changed = to_activity_row(
        _row(
            id=2,
            event_type=ACTIVITY_DUE_DATE_CHANGED,
            old_value="2026-09-20",
            new_value="2026-09-25",
        ),
        _stamp,
    )
    assert due_changed["summary"] == "Due date changed: 20 Sep 2026 → 25 Sep 2026"
    due_removed = to_activity_row(
        _row(id=3, event_type=ACTIVITY_DUE_DATE_REMOVED, old_value="2026-09-25"),
        _stamp,
    )
    assert due_removed["summary"] == "Due date removed: 25 Sep 2026"
    assigned = to_activity_row(
        _row(id=4, event_type=ACTIVITY_MILESTONE_ASSIGNED, new_value="Export Reliability"),
        _stamp,
    )
    assert assigned["summary"] == "Milestone assigned: Export Reliability"
    assert "1" not in assigned["summary"]
    changed = to_activity_row(
        _row(
            id=5,
            event_type=ACTIVITY_MILESTONE_CHANGED,
            old_value="Export Reliability",
            new_value="Mobile & Accessibility",
        ),
        _stamp,
    )
    assert (
        changed["summary"]
        == "Milestone changed: Export Reliability → Mobile & Accessibility"
    )
    removed = to_activity_row(
        _row(
            id=6,
            event_type=ACTIVITY_MILESTONE_REMOVED,
            old_value="Export Reliability",
        ),
        _stamp,
    )
    assert removed["summary"] == "Milestone removed: Export Reliability"


def test_existing_event_summaries_still_render():
    assert to_activity_row(_row(event_type=ACTIVITY_TAG_ADDED, new_value="API"), _stamp)[
        "summary"
    ] == "Tag added: API"
    assert to_activity_row(
        _row(id=2, event_type=ACTIVITY_ARCHIVED), _stamp
    )["summary"] == "Issue archived"
    assert to_activity_row(
        _row(
            id=3,
            event_type=ACTIVITY_RELATION_ADDED,
            field_name="blocks",
            new_value="#4 — Child",
        ),
        _stamp,
    )["summary"] == "Relation added: blocks #4 — Child"
    assert to_activity_row(
        _row(id=4, event_type=ACTIVITY_SUBTASK_ADDED, new_value="#9 — Child"),
        _stamp,
    )["summary"] == "Subtask added: #9 — Child"


def test_absolute_date_grouping_and_id_order():
    newer = to_activity_row(_row(id=2, created_at=CLOCK), _stamp)
    older = to_activity_row(_row(id=1, event_type=ACTIVITY_ARCHIVED, created_at=EARLIER), _stamp)
    same_time_newer_id = to_activity_row(
        _row(id=4, event_type=ACTIVITY_RESTORED, created_at=CLOCK), _stamp
    )
    rows = [same_time_newer_id, newer, older]
    groups = group_activity_rows(rows)
    assert [group["date_label"] for group in groups] == ["14 Sep 2026", "13 Sep 2026"]
    assert [event["id"] for event in groups[0]["events"]] == [4, 2]
    flat = flatten_timeline_groups(groups)
    assert [row["kind"] for row in flat] == ["heading", "event", "event", "heading", "event"]
    assert flat[0]["date_label"] == "14 Sep 2026"
    assert newer["time_label"] == "10:42 AM"
    assert older["time_label"] == "9:30 AM"
    assert format_time_label(datetime(2026, 9, 4, 0, 5)) == "12:05 AM"


def test_category_filter_and_empty_text():
    rows = [
        to_activity_row(_row(event_type=ACTIVITY_CREATED), _stamp),
        to_activity_row(
            _row(id=2, event_type=ACTIVITY_DUE_DATE_SET, new_value="2026-09-20"),
            _stamp,
        ),
    ]
    planning = filter_activity_rows(rows, TIMELINE_CATEGORY_PLANNING)
    assert len(planning) == 1
    assert planning[0]["event_type"] == ACTIVITY_DUE_DATE_SET
    assert filter_activity_rows(rows, "All") == rows
    assert timeline_empty_text(TIMELINE_CATEGORY_PLANNING) == "No Planning activity yet."
    assert timeline_empty_text("All") == TIMELINE_EMPTY["All"]
    assert "Today" not in newer_date_label()


def newer_date_label() -> str:
    return to_activity_row(_row(), _stamp)["date_group"]
