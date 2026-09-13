"""Canonical demo dataset invariants."""

from datetime import date, datetime

from trackr.demo_data import (
    BANNED_TITLE_PHRASES,
    DEMO_DATA_VERSION,
    DEMO_TEMPLATES,
    materialize,
    validate_dataset,
    was_reopened,
)


def test_version_and_size():
    assert DEMO_DATA_VERSION == "1.0"
    assert len(DEMO_TEMPLATES) == 28
    assert [template["id"] for template in DEMO_TEMPLATES] == list(range(1, 29))


def test_materialize_fixed_anchor():
    issues = materialize(date(2026, 9, 14))
    validate_dataset(issues, anchor=date(2026, 9, 14))
    assert len(issues) == 28
    activity = 28 + sum(len(spec["events"]) for spec in issues)
    assert activity == 73
    assert sum(1 for spec in issues if was_reopened(spec["events"])) == 3


def test_enums_and_banned_titles():
    issues = materialize(date(2026, 9, 14))
    for spec in issues:
        lowered = spec["title"].lower()
        for phrase in BANNED_TITLE_PHRASES:
            assert phrase not in lowered
        assert spec["status"] in ("Open", "In Progress", "Resolved")
        assert spec["priority"] in ("Critical", "High", "Medium", "Low")


def test_resolved_at_lifecycle():
    issues = materialize(date(2026, 9, 14))
    for spec in issues:
        if spec["status"] == "Resolved":
            assert spec["resolved_at"] is not None
            assert spec["resolved_at"] >= spec["created_at"]
        else:
            assert spec["resolved_at"] is None
        assert spec["updated_at"] >= spec["created_at"]
        if was_reopened(spec["events"]):
            assert spec["status"] != "Resolved"


def test_future_anchor_preserves_logic():
    current = materialize(date(2026, 9, 14))
    future = materialize(date(2027, 2, 15))
    validate_dataset(future, anchor=date(2027, 2, 15))
    assert max(spec["created_at"] for spec in future).year == 2027
    now = datetime(2027, 2, 15, 12, 0, 0)
    unresolved = [spec for spec in future if spec["status"] != "Resolved"]
    oldest = min(spec["created_at"] for spec in unresolved)
    newest = max(spec["created_at"] for spec in unresolved)
    oldest_age = (now - oldest).total_seconds() / 86400
    newest_age = (now - newest).total_seconds() / 86400
    assert 35 <= oldest_age <= 45
    assert newest_age < 2
    for left, right in zip(current, future):
        if left["resolved_at"] and right["resolved_at"]:
            assert (left["resolved_at"] - left["created_at"]) == (
                right["resolved_at"] - right["created_at"]
            )
