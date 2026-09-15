"""Analytics helpers against the canonical seed and a fixed now."""

from datetime import datetime

from trackr.analytics import (
    aging_and_oldest,
    assignee_workload,
    created_vs_resolved,
    critical_unresolved,
    most_active_issues,
    oldest_unresolved_age_days,
    priority_breakdown,
    reopened_issue_count,
    resolution_from_rows,
    resolved_issue_rows,
    status_change_count,
    status_summary,
    unresolved_issue_rows,
    unresolved_priority_counts,
)
from trackr.constants import ACTIVITY_FIELD_CHANGED
from trackr.models import Issue, IssueActivity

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


def test_resolution_averages_include_archived_history(seeded_session):
    rows = resolved_issue_rows(seeded_session)
    assert len(rows) == 11
    average, median, by_priority = resolution_from_rows(rows)
    assert average is not None
    assert median is not None
    hours = {row["label"]: row["hours"] for row in by_priority}
    assert hours["High"] is not None


def test_aging_and_oldest(seeded_session):
    aging, oldest = aging_and_oldest(unresolved_issue_rows(seeded_session), NOW)
    counts = {row["label"]: row["count"] for row in aging}
    assert sum(counts.values()) == 18
    assert counts["15+ days"] >= 1
    assert oldest[0]["age_days"] == 43.1
    assert all(row["id"] not in {29, 30} for row in oldest)


def test_reopened_count(seeded_session):
    assert reopened_issue_count(seeded_session) == 3


def test_unresolved_priority_counts(seeded_session):
    rows = unresolved_priority_counts(seeded_session)
    counts = {row["label"]: row["count"] for row in rows}
    assert counts["Critical"] == 3
    assert sum(counts.values()) == 18


def test_created_vs_resolved_is_historical(seeded_session):
    trend = created_vs_resolved(seeded_session)
    periods = {row["period"]: row for row in trend}
    assert periods["Jun 2026"]["created"] == 3
    assert periods["Sep 2026"]["created"] == 9
    assert periods["Sep 2026"]["resolved"] == 1
    assert periods["Apr 2026"]["created"] >= 1
    assert periods["Apr 2026"]["resolved"] >= 1
    assert periods["May 2026"]["created"] >= 1


def test_archived_open_critical_does_not_change_current_metrics(seeded_session):
    baseline_summary = status_summary(seeded_session)
    baseline_critical = critical_unresolved(seeded_session)
    baseline_unresolved = unresolved_issue_rows(seeded_session)
    baseline_aging, baseline_oldest = aging_and_oldest(baseline_unresolved, NOW)
    baseline_workload = assignee_workload(seeded_session)
    baseline_priorities = priority_breakdown(seeded_session)
    baseline_oldest_age = oldest_unresolved_age_days(seeded_session, NOW)
    baseline_active = most_active_issues(seeded_session)
    baseline_reopened = reopened_issue_count(seeded_session)
    baseline_unresolved_priority = unresolved_priority_counts(seeded_session)

    extra = Issue(
        title="Queued payment retry storm after provider timeout",
        description="Archived contamination fixture.",
        status="Open",
        priority="Critical",
        category="Backend",
        assignee="Priya Shah",
        created_at=datetime(2026, 6, 1, 12, 0, 0),
        updated_at=NOW,
        archived_at=NOW,
    )
    seeded_session.add(extra)
    seeded_session.flush()
    seeded_session.add(
        IssueActivity(
            issue_id=extra.id,
            event_type=ACTIVITY_FIELD_CHANGED,
            field_name="status",
            old_value="Resolved",
            new_value="Open",
            created_at=datetime(2026, 6, 2, 12, 0, 0),
        )
    )
    seeded_session.add(
        IssueActivity(
            issue_id=extra.id,
            event_type=ACTIVITY_FIELD_CHANGED,
            field_name="priority",
            old_value="High",
            new_value="Critical",
            created_at=datetime(2026, 6, 3, 12, 0, 0),
        )
    )
    seeded_session.commit()

    assert status_summary(seeded_session) == baseline_summary
    assert critical_unresolved(seeded_session) == baseline_critical
    assert unresolved_issue_rows(seeded_session) == baseline_unresolved
    aging, oldest = aging_and_oldest(unresolved_issue_rows(seeded_session), NOW)
    assert aging == baseline_aging
    assert oldest == baseline_oldest
    assert assignee_workload(seeded_session) == baseline_workload
    assert priority_breakdown(seeded_session) == baseline_priorities
    assert oldest_unresolved_age_days(seeded_session, NOW) == baseline_oldest_age
    assert most_active_issues(seeded_session) == baseline_active
    assert reopened_issue_count(seeded_session) == baseline_reopened
    assert unresolved_priority_counts(seeded_session) == baseline_unresolved_priority


def test_archived_reopened_issue_leaves_operational_kpi(session):
    issue = Issue(
        title="Login lockout after password reset",
        status="Open",
        priority="High",
        category="Authentication",
        created_at=datetime(2026, 8, 1, 12, 0, 0),
        updated_at=datetime(2026, 8, 4, 12, 0, 0),
    )
    session.add(issue)
    session.flush()
    session.add(
        IssueActivity(
            issue_id=issue.id,
            event_type=ACTIVITY_FIELD_CHANGED,
            field_name="status",
            old_value="Resolved",
            new_value="Open",
            created_at=datetime(2026, 8, 2, 12, 0, 0),
        )
    )
    session.commit()
    assert reopened_issue_count(session) == 1
    issue.archived_at = datetime(2026, 8, 4, 12, 0, 0)
    session.add(issue)
    session.commit()
    assert reopened_issue_count(session) == 0
    assert status_change_count(session) == 1


def test_historical_status_changes_include_archived(seeded_session):
    before = status_change_count(seeded_session)
    extra = Issue(
        title="Expired TLS certificate on inbound webhook",
        status="Resolved",
        priority="Medium",
        category="Backend",
        created_at=datetime(2026, 5, 1, 12, 0, 0),
        updated_at=datetime(2026, 5, 10, 12, 0, 0),
        resolved_at=datetime(2026, 5, 4, 12, 0, 0),
        archived_at=datetime(2026, 5, 10, 12, 0, 0),
    )
    seeded_session.add(extra)
    seeded_session.flush()
    seeded_session.add(
        IssueActivity(
            issue_id=extra.id,
            event_type=ACTIVITY_FIELD_CHANGED,
            field_name="status",
            old_value="Open",
            new_value="Resolved",
            created_at=datetime(2026, 5, 4, 12, 0, 0),
        )
    )
    seeded_session.commit()
    assert status_change_count(seeded_session) == before + 1
    trend = created_vs_resolved(seeded_session)
    periods = {row["period"]: row for row in trend}
    assert periods["May 2026"]["resolved"] >= 1


def test_parent_children_and_relations_do_not_multiply_kpis(session):
    from trackr.constants import RELATION_BLOCKS, RELATION_RELATES_TO
    from trackr.services.issues import create_issue
    from trackr.services.relations import create_issue_relation
    from trackr.services.subtasks import set_issue_parent

    valid = {
        "title": "Parent",
        "description": "",
        "status": "Open",
        "priority": "High",
        "category": "Backend",
        "assignee": "Priya Shah",
    }
    clock = datetime(2026, 8, 1, 10, 0, 0)
    parent = create_issue(session, valid, now=clock).issue
    children = []
    for title in ("Child A", "Child B", "Child C"):
        child = create_issue(session, {**valid, "title": title}, now=clock).issue
        children.append(child)
        set_issue_parent(session, child.id, parent.id, now=clock)
    create_issue_relation(
        session, parent.id, children[0].id, RELATION_BLOCKS, now=clock
    )
    create_issue_relation(
        session, children[1].id, children[2].id, RELATION_RELATES_TO, now=clock
    )
    session.commit()
    total, open_count, in_progress, resolved, _rate = status_summary(session)
    assert total == 4
    assert open_count == 4
    assert in_progress == 0
    assert resolved == 0
    assert len(unresolved_issue_rows(session)) == 4
    assert critical_unresolved(session) == (0, 0.0)


def test_due_and_milestone_metadata_do_not_change_kpis(seeded_session):
    from datetime import date

    from trackr.models import Issue
    from trackr.services.milestones import create_milestone

    baseline_summary = status_summary(seeded_session)
    baseline_critical = critical_unresolved(seeded_session)
    baseline_unresolved = unresolved_issue_rows(seeded_session)
    baseline_active = most_active_issues(seeded_session)
    baseline_reopened = reopened_issue_count(seeded_session)
    milestone = create_milestone(seeded_session, name="Extra").milestone
    issue = seeded_session.get(Issue, 1)
    issue.due_date = date(2026, 9, 1)
    issue.milestone_id = milestone.id
    seeded_session.add(issue)
    seeded_session.commit()
    assert status_summary(seeded_session) == baseline_summary
    assert critical_unresolved(seeded_session) == baseline_critical
    assert unresolved_issue_rows(seeded_session) == baseline_unresolved
    assert most_active_issues(seeded_session) == baseline_active
    assert reopened_issue_count(seeded_session) == baseline_reopened
