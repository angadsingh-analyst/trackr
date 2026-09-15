"""Due-state helpers and issue planning mutations."""

from datetime import date, datetime

from sqlmodel import select

from trackr.constants import (
    ACTIVITY_DUE_DATE_CHANGED,
    ACTIVITY_DUE_DATE_REMOVED,
    ACTIVITY_DUE_DATE_SET,
    ACTIVITY_MILESTONE_ASSIGNED,
    ACTIVITY_MILESTONE_CHANGED,
    ACTIVITY_MILESTONE_REMOVED,
    DUE_NONE,
    DUE_OVERDUE,
    DUE_SOON,
    DUE_TODAY,
    DUE_UPCOMING,
    SORT_DUE_DATE,
)
from trackr.models import Issue, IssueActivity
from trackr.planning import format_due_label, issue_due_state
from trackr.queries.issues import filtered_issue_statement
from trackr.queries.milestones import dashboard_planning_counts, next_active_milestone
from trackr.services.issues import archive_issue, create_issue, set_issue_planning, update_issue
from trackr.services.milestones import complete_milestone, create_milestone
from trackr.services.tags import create_or_get_tag, set_issue_tags

CLOCK = datetime(2026, 8, 1, 10, 0, 0)
LATER = datetime(2026, 8, 2, 11, 0, 0)
TODAY = date(2026, 8, 1)
VALID = {
    "title": "Planning issue",
    "description": "Body",
    "status": "Open",
    "priority": "High",
    "category": "Backend",
    "assignee": "Priya Shah",
}


def _issue(session, **overrides):
    result = create_issue(session, {**VALID, **overrides}, now=CLOCK)
    session.commit()
    return result.issue


def test_issue_due_states():
    assert issue_due_state(date(2026, 7, 31), "Open", None, TODAY) == DUE_OVERDUE
    assert issue_due_state(date(2026, 7, 31), "In Progress", None, TODAY) == DUE_OVERDUE
    assert issue_due_state(date(2026, 7, 31), "Resolved", None, TODAY) == DUE_NONE
    assert issue_due_state(date(2026, 7, 31), "Open", CLOCK, TODAY) == DUE_NONE
    assert issue_due_state(TODAY, "Open", None, TODAY) == DUE_TODAY
    assert issue_due_state(date(2026, 8, 2), "Open", None, TODAY) == DUE_SOON
    assert issue_due_state(date(2026, 8, 8), "Open", None, TODAY) == DUE_SOON
    assert issue_due_state(date(2026, 8, 9), "Open", None, TODAY) == DUE_UPCOMING
    assert issue_due_state(None, "Open", None, TODAY) == DUE_NONE
    assert format_due_label(date(2026, 8, 12), DUE_OVERDUE) == "Overdue · 12 Aug 2026"
    assert format_due_label(date(2026, 8, 15), DUE_TODAY) == "Due today · 15 Aug 2026"
    assert format_due_label(date(2026, 8, 18), DUE_SOON) == "Due soon · 18 Aug 2026"
    assert format_due_label(date(2026, 10, 20), DUE_UPCOMING) == "20 Oct 2026"
    assert format_due_label(date(2026, 8, 12), DUE_NONE) == "12 Aug 2026"


def test_due_set_change_remove_noop(session):
    issue = _issue(session)
    first = set_issue_planning(
        session, issue.id, due_date=date(2026, 8, 10), milestone_id=None, now=LATER
    )
    session.commit()
    assert first.status == "updated"
    assert first.issue.due_date == date(2026, 8, 10)
    assert first.issue.updated_at == LATER
    same = set_issue_planning(
        session,
        issue.id,
        due_date=date(2026, 8, 10),
        milestone_id=None,
        now=datetime(2026, 8, 3),
    )
    assert same.status == "unchanged"
    assert same.issue.updated_at == LATER
    set_issue_planning(
        session,
        issue.id,
        due_date=date(2026, 8, 12),
        milestone_id=None,
        now=datetime(2026, 8, 3),
    )
    session.commit()
    removed = set_issue_planning(
        session, issue.id, due_date=None, milestone_id=None, now=datetime(2026, 8, 4)
    )
    session.commit()
    types = [
        row.event_type
        for row in session.exec(select(IssueActivity)).all()
        if row.event_type != "created"
    ]
    assert types == [
        ACTIVITY_DUE_DATE_SET,
        ACTIVITY_DUE_DATE_CHANGED,
        ACTIVITY_DUE_DATE_REMOVED,
    ]
    assert removed.issue.updated_at == datetime(2026, 8, 4)


def test_milestone_assign_change_remove_and_snapshot(session):
    first = create_milestone(session, name="Export Reliability", now=CLOCK).milestone
    second = create_milestone(session, name="Mobile & Accessibility", now=CLOCK).milestone
    session.commit()
    issue = _issue(session)
    set_issue_planning(session, issue.id, due_date=None, milestone_id=first.id, now=LATER)
    session.commit()
    set_issue_planning(
        session, issue.id, due_date=None, milestone_id=second.id, now=datetime(2026, 8, 3)
    )
    session.commit()
    set_issue_planning(
        session, issue.id, due_date=None, milestone_id=None, now=datetime(2026, 8, 4)
    )
    session.commit()
    types = [
        row.event_type
        for row in session.exec(select(IssueActivity)).all()
        if row.event_type != "created"
    ]
    assert types == [
        ACTIVITY_MILESTONE_ASSIGNED,
        ACTIVITY_MILESTONE_CHANGED,
        ACTIVITY_MILESTONE_REMOVED,
    ]
    snapshots = [
        (row.old_value, row.new_value)
        for row in session.exec(select(IssueActivity)).all()
        if row.event_type.startswith("milestone_")
    ]
    assert snapshots == [
        (None, "Export Reliability"),
        ("Export Reliability", "Mobile & Accessibility"),
        ("Mobile & Accessibility", None),
    ]
    first.name = "Renamed"
    session.add(first)
    session.commit()
    assigned = [
        row.new_value
        for row in session.exec(select(IssueActivity)).all()
        if row.event_type == ACTIVITY_MILESTONE_ASSIGNED
    ]
    assert assigned == ["Export Reliability"]


def test_unknown_and_completed_assignment_rules(session):
    issue = _issue(session)
    assert (
        set_issue_planning(session, issue.id, due_date=None, milestone_id=404).status
        == "invalid"
    )
    done = create_milestone(session, name="Data Integrity", now=CLOCK).milestone
    active = create_milestone(session, name="Export", now=CLOCK).milestone
    other = create_milestone(session, name="Mobile", now=CLOCK).milestone
    session.commit()
    complete_milestone(session, done.id, now=LATER)
    session.commit()
    assert (
        set_issue_planning(session, issue.id, due_date=None, milestone_id=done.id).status
        == "invalid"
    )
    set_issue_planning(session, issue.id, due_date=None, milestone_id=active.id, now=LATER)
    session.commit()
    complete_milestone(session, active.id, now=datetime(2026, 8, 3))
    session.commit()
    retained = set_issue_planning(
        session, issue.id, due_date=None, milestone_id=active.id, now=datetime(2026, 8, 4)
    )
    assert retained.status == "unchanged"
    due_only = set_issue_planning(
        session,
        issue.id,
        due_date=date(2026, 8, 12),
        milestone_id=active.id,
        now=datetime(2026, 8, 4),
    )
    session.commit()
    assert due_only.status == "updated"
    assert due_only.issue.milestone_id == active.id
    moved = set_issue_planning(
        session,
        issue.id,
        due_date=date(2026, 8, 12),
        milestone_id=other.id,
        now=datetime(2026, 8, 5),
    )
    session.commit()
    assert moved.status == "updated"
    assert moved.issue.milestone_id == other.id


def test_completed_assignment_can_be_cleared(session):
    active = create_milestone(session, name="Export", now=CLOCK).milestone
    session.commit()
    issue = create_issue(session, VALID, now=CLOCK, milestone_id=active.id).issue
    session.commit()
    complete_milestone(session, active.id, now=LATER)
    session.commit()
    cleared = set_issue_planning(
        session, issue.id, due_date=None, milestone_id=None, now=datetime(2026, 8, 4)
    )
    session.commit()
    assert cleared.status == "updated"
    assert cleared.issue.milestone_id is None


def test_archived_and_missing_planning(session):
    issue = _issue(session)
    archive_issue(session, issue.id, now=LATER)
    session.commit()
    assert (
        set_issue_planning(
            session, issue.id, due_date=date(2026, 8, 10), milestone_id=None
        ).status
        == "invalid_state"
    )
    assert (
        set_issue_planning(session, 404, due_date=None, milestone_id=None).status
        == "missing"
    )


def test_create_atomic_planning_tags_parent(session):
    parent = _issue(session)
    milestone = create_milestone(session, name="Export", now=CLOCK).milestone
    tag = create_or_get_tag(session, "Regression").tag
    session.commit()
    result = create_issue(
        session,
        {**VALID, "title": "Child"},
        now=LATER,
        due_date=date(2026, 8, 10),
        milestone_id=milestone.id,
        tag_ids=[tag.id],
        parent_issue_id=parent.id,
    )
    session.commit()
    events = list(
        session.exec(
            select(IssueActivity)
            .where(IssueActivity.issue_id == result.issue.id)
            .order_by(IssueActivity.id)
        ).all()
    )
    assert [row.event_type for row in events] == [
        "created",
        ACTIVITY_DUE_DATE_SET,
        ACTIVITY_MILESTONE_ASSIGNED,
        "tag_added",
        "parent_set",
    ]


def test_create_invalid_planning_rolls_back(session):
    result = create_issue(session, VALID, now=CLOCK, milestone_id=404)
    assert result.status == "invalid"
    session.rollback()
    assert session.exec(select(Issue)).first() is None


def test_edit_planning_only_keeps_completed_assignment(session):
    milestone = create_milestone(session, name="Export", now=CLOCK).milestone
    session.commit()
    issue = create_issue(session, VALID, now=CLOCK, milestone_id=milestone.id).issue
    session.commit()
    complete_milestone(session, milestone.id, now=LATER)
    session.commit()
    planning = set_issue_planning(
        session,
        issue.id,
        due_date=date(2026, 8, 9),
        milestone_id=milestone.id,
        now=datetime(2026, 8, 3),
    )
    session.commit()
    assert planning.status == "updated"
    field_only = update_issue(
        session, issue.id, {**VALID, "priority": "Low"}, now=datetime(2026, 8, 4)
    )
    session.commit()
    assert field_only.status == "updated"
    tag = create_or_get_tag(session, "Regression").tag
    session.commit()
    assert set_issue_tags(session, issue.id, [tag.id], now=datetime(2026, 8, 5)).status == "updated"
    session.refresh(issue)
    assert issue.milestone_id == milestone.id


def test_due_date_sort_dated_first(session):
    undated = _issue(session, title="Undated")
    later = create_issue(
        session, {**VALID, "title": "Later"}, now=CLOCK, due_date=date(2026, 8, 20)
    ).issue
    earlier = create_issue(
        session, {**VALID, "title": "Earlier"}, now=LATER, due_date=date(2026, 8, 10)
    ).issue
    session.commit()
    rows = list(
        session.exec(
            filtered_issue_statement("", "All", "All", "All", "All", None, SORT_DUE_DATE)
        ).all()
    )
    assert [row.id for row in rows] == [earlier.id, later.id, undated.id]


def test_dashboard_planning_counts(session):
    create_issue(session, VALID, now=CLOCK, due_date=date(2026, 7, 31))
    create_issue(session, {**VALID, "title": "Today"}, now=CLOCK, due_date=TODAY)
    create_issue(session, {**VALID, "title": "Soon"}, now=CLOCK, due_date=date(2026, 8, 8))
    create_issue(session, {**VALID, "title": "Later"}, now=CLOCK, due_date=date(2026, 8, 9))
    create_issue(
        session,
        {**VALID, "title": "Resolved overdue", "status": "Resolved"},
        now=CLOCK,
        due_date=date(2026, 7, 31),
    )
    archived = create_issue(
        session,
        {**VALID, "title": "Archived overdue"},
        now=CLOCK,
        due_date=date(2026, 7, 31),
    ).issue
    session.commit()
    archive_issue(session, archived.id, now=LATER)
    session.commit()
    overdue, due_soon = dashboard_planning_counts(session, TODAY)
    assert overdue == 1
    assert due_soon == 2
    dated = create_milestone(
        session, name="Export", due_date=date(2026, 8, 10), now=CLOCK
    ).milestone
    create_milestone(session, name="Alpha", now=CLOCK)
    session.commit()
    assert next_active_milestone(session).id == dated.id

