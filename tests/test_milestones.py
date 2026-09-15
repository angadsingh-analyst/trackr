"""Milestone lifecycle, progress, and assignment-option helpers."""

from datetime import date, datetime

from sqlmodel import select

from trackr.constants import DUE_NONE, DUE_OVERDUE, DUE_SOON, DUE_TODAY
from trackr.models import Milestone
from trackr.planning import milestone_due_state
from trackr.queries.milestones import (
    completed_option,
    issues_for_milestone,
    milestone_issue_rows,
    milestone_list_rows,
    milestone_options,
    milestone_progress,
)
from trackr.services.issues import archive_issue, create_issue
from trackr.services.milestones import (
    complete_milestone,
    create_milestone,
    reopen_milestone,
    update_milestone,
)

CLOCK = datetime(2026, 8, 1, 10, 0, 0)
LATER = datetime(2026, 8, 2, 11, 0, 0)
TODAY = date(2026, 8, 1)
VALID = {
    "title": "Assigned issue",
    "description": "Body",
    "status": "Open",
    "priority": "High",
    "category": "Backend",
    "assignee": "Priya Shah",
}


def test_create_milestone(session):
    result = create_milestone(
        session, name="  Export   Reliability ", description=" Finish CSV ", now=CLOCK
    )
    session.commit()
    assert result.status == "created"
    assert result.milestone is not None
    assert result.milestone.name == "Export Reliability"
    assert result.milestone.description == "Finish CSV"
    assert result.milestone.completed_at is None
    assert result.milestone.created_at == CLOCK
    assert result.milestone.updated_at == CLOCK


def test_create_rejects_blank_name(session):
    result = create_milestone(session, name="   ")
    assert result.status == "invalid"
    assert session.exec(select(Milestone)).first() is None


def test_duplicate_names_allowed(session):
    first = create_milestone(session, name="Export Reliability", now=CLOCK)
    second = create_milestone(session, name="Export Reliability", now=LATER)
    session.commit()
    assert first.status == "created"
    assert second.status == "created"
    names = [row.name for row in session.exec(select(Milestone)).all()]
    assert names == ["Export Reliability", "Export Reliability"]


def test_description_preserves_internal_whitespace(session):
    result = create_milestone(
        session,
        name="Notes",
        description="  line one\n\n  indented  two  ",
        now=CLOCK,
    )
    session.commit()
    assert result.milestone is not None
    assert result.milestone.description == "line one\n\n  indented  two"


def test_update_and_unchanged(session):
    created = create_milestone(session, name="Export", description="", now=CLOCK)
    session.commit()
    unchanged = update_milestone(
        session, created.milestone.id, name="Export", description="", now=LATER
    )
    assert unchanged.status == "unchanged"
    assert unchanged.milestone.updated_at == CLOCK
    updated = update_milestone(
        session,
        created.milestone.id,
        name="Export Reliability",
        description="CSV",
        due_date=date(2026, 8, 10),
        now=LATER,
    )
    session.commit()
    assert updated.status == "updated"
    assert updated.milestone.name == "Export Reliability"
    assert updated.milestone.updated_at == LATER


def test_update_missing(session):
    assert update_milestone(session, 404, name="Gone").status == "missing"


def test_completed_edit_rejected(session):
    created = create_milestone(session, name="Export", now=CLOCK)
    session.commit()
    complete_milestone(session, created.milestone.id, now=LATER)
    session.commit()
    result = update_milestone(session, created.milestone.id, name="Renamed", now=LATER)
    assert result.status == "invalid_state"
    session.refresh(created.milestone)
    assert created.milestone.name == "Export"


def test_complete_and_already_complete(session):
    created = create_milestone(session, name="Export", now=CLOCK)
    session.commit()
    first = complete_milestone(session, created.milestone.id, now=LATER)
    session.commit()
    assert first.status == "completed"
    assert first.milestone.completed_at == LATER
    assert first.milestone.updated_at == LATER
    second = complete_milestone(session, created.milestone.id, now=datetime(2026, 8, 3))
    assert second.status == "unchanged"
    assert second.milestone.completed_at == LATER


def test_reopen_and_already_active(session):
    created = create_milestone(session, name="Export", now=CLOCK)
    session.commit()
    already = reopen_milestone(session, created.milestone.id, now=LATER)
    assert already.status == "unchanged"
    complete_milestone(session, created.milestone.id, now=LATER)
    session.commit()
    reopened = reopen_milestone(session, created.milestone.id, now=datetime(2026, 8, 3))
    session.commit()
    assert reopened.status == "reopened"
    assert reopened.milestone.completed_at is None
    assert reopened.milestone.updated_at == datetime(2026, 8, 3)


def test_complete_does_not_mutate_issues(session):
    milestone = create_milestone(session, name="Export", now=CLOCK).milestone
    session.commit()
    issue = create_issue(session, VALID, now=CLOCK, milestone_id=milestone.id).issue
    session.commit()
    complete_milestone(session, milestone.id, now=LATER)
    session.commit()
    session.refresh(issue)
    assert issue.status == "Open"
    assert issue.archived_at is None
    assert issue.milestone_id == milestone.id
    assert issue.due_date is None
    assert issue.updated_at == CLOCK


def test_progress_excludes_archived(session):
    milestone = create_milestone(session, name="Export", now=CLOCK).milestone
    session.commit()
    resolved = create_issue(
        session,
        {**VALID, "title": "A", "status": "Resolved"},
        now=CLOCK,
        milestone_id=milestone.id,
    ).issue
    open_issue = create_issue(
        session, {**VALID, "title": "B"}, now=CLOCK, milestone_id=milestone.id
    ).issue
    archived = create_issue(
        session,
        {**VALID, "title": "C", "status": "Resolved"},
        now=CLOCK,
        milestone_id=milestone.id,
    ).issue
    session.commit()
    archive_issue(session, archived.id, now=LATER)
    session.commit()
    progress = milestone_progress(session, milestone.id)
    assert progress == {
        "resolved": 1,
        "total": 2,
        "summary": "1 of 2 issues resolved",
    }
    empty = create_milestone(session, name="Empty", now=CLOCK).milestone
    session.commit()
    zero = milestone_progress(session, empty.id)
    assert zero["summary"] == "0 of 0 issues resolved"
    assigned = issues_for_milestone(session, milestone.id)
    assert {issue.id for issue in assigned} == {resolved.id, open_issue.id, archived.id}
    active, archived_rows = milestone_issue_rows(assigned, TODAY)
    assert {row["id"] for row in active} == {resolved.id, open_issue.id}
    assert {row["id"] for row in archived_rows} == {archived.id}


def test_active_options_order_and_completed_current(session):
    undated = create_milestone(session, name="Zebra", now=CLOCK).milestone
    later = create_milestone(
        session, name="Mobile", due_date=date(2026, 8, 20), now=CLOCK
    ).milestone
    earlier = create_milestone(
        session, name="Export", due_date=date(2026, 8, 10), now=CLOCK
    ).milestone
    done = create_milestone(session, name="Data Integrity", now=CLOCK).milestone
    session.commit()
    complete_milestone(session, done.id, now=LATER)
    session.commit()
    options = milestone_options(session)
    assert [item["id"] for item in options] == [earlier.id, later.id, undated.id]
    assert all(item["is_completed"] is False for item in options)
    current = completed_option(done)
    assert current["label"] == "Data Integrity (Completed)"
    assert current["is_completed"] is True


def test_list_splits_active_and_completed(session):
    create_milestone(session, name="Export", due_date=date(2026, 7, 31), now=CLOCK)
    done = create_milestone(session, name="Data Integrity", now=CLOCK).milestone
    session.commit()
    complete_milestone(session, done.id, now=LATER)
    session.commit()
    active_rows, completed_rows = milestone_list_rows(session, TODAY)
    assert [row["name"] for row in active_rows] == ["Export"]
    assert active_rows[0]["due_state"] == DUE_OVERDUE
    assert active_rows[0]["state_label"] == "Active"
    assert [row["name"] for row in completed_rows] == ["Data Integrity"]
    assert completed_rows[0]["state_label"] == "Completed"


def test_milestone_due_states():
    assert milestone_due_state(date(2026, 7, 31), None, TODAY) == DUE_OVERDUE
    assert milestone_due_state(TODAY, None, TODAY) == DUE_TODAY
    assert milestone_due_state(date(2026, 8, 8), None, TODAY) == DUE_SOON
    assert milestone_due_state(date(2026, 7, 31), CLOCK, TODAY) == DUE_NONE
