"""Activity display mapping for archive and restore events."""

from datetime import datetime

from trackr.activity import to_activity_row
from trackr.constants import ACTIVITY_ARCHIVED, ACTIVITY_RESTORED
from trackr.models import IssueActivity

CLOCK = datetime(2026, 8, 1, 10, 0, 0)


def _stamp(_value):
    return "1 Aug 2026, 10:00 AM"


def test_archived_activity_mapping():
    row = IssueActivity(
        id=1,
        issue_id=1,
        event_type=ACTIVITY_ARCHIVED,
        created_at=CLOCK,
    )
    mapped = to_activity_row(row, _stamp)
    assert mapped["summary"] == "Issue archived"
    assert mapped["show_values"] is False
    assert mapped["old_value"] == ""
    assert mapped["new_value"] == ""


def test_restored_activity_mapping():
    row = IssueActivity(
        id=2,
        issue_id=1,
        event_type=ACTIVITY_RESTORED,
        created_at=CLOCK,
    )
    mapped = to_activity_row(row, _stamp)
    assert mapped["summary"] == "Issue restored"
    assert mapped["show_values"] is False
    assert mapped["old_value"] == ""
    assert mapped["new_value"] == ""
