"""Analytics helpers against the canonical seed and a fixed now."""

from datetime import datetime

from trackr.analytics import (
    aging_and_oldest,
    created_vs_resolved,
    critical_unresolved,
    reopened_issue_count,
    resolution_from_rows,
    resolved_issue_rows,
    status_summary,
    unresolved_issue_rows,
    unresolved_priority_counts,
)

NOW = datetime(2026, 9, 14, 12, 0, 0)


def test_status_summary(seeded_session):
    total, open_count, in_progress, resolved, rate = status_summary(seeded_session)
    assert total == 28
    assert open_count == 10
    assert in_progress == 8
    assert resolved == 10
    assert round(rate, 1) == 35.7


def test_critical_unresolved(seeded_session):
    count, rate = critical_unresolved(seeded_session)
    assert count == 3
    assert rate == 60.0


def test_resolution_averages(seeded_session):
    average, median, by_priority = resolution_from_rows(
        resolved_issue_rows(seeded_session)
    )
    assert average == 98.3
    assert median == 109.3
    hours = {row["label"]: row["hours"] for row in by_priority}
    assert hours["Critical"] == 31.2
    assert hours["High"] == 67.5
    assert hours["Medium"] == 125.5
    assert hours["Low"] == 170.9


def test_aging_and_oldest(seeded_session):
    aging, oldest = aging_and_oldest(unresolved_issue_rows(seeded_session), NOW)
    counts = {row["label"]: row["count"] for row in aging}
    assert sum(counts.values()) == 18
    assert counts["15+ days"] >= 1
    assert oldest[0]["age_days"] == 43.1


def test_reopened_count(seeded_session):
    assert reopened_issue_count(seeded_session) == 3


def test_unresolved_priority_counts(seeded_session):
    rows = unresolved_priority_counts(seeded_session)
    counts = {row["label"]: row["count"] for row in rows}
    assert counts["Critical"] == 3
    assert sum(counts.values()) == 18


def test_created_vs_resolved(seeded_session):
    trend = created_vs_resolved(seeded_session)
    periods = {row["period"]: row for row in trend}
    assert periods["Jun 2026"]["created"] == 3
    assert periods["Sep 2026"]["created"] == 9
    assert periods["Sep 2026"]["resolved"] == 1
