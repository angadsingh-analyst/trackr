"""Status and resolved_at lifecycle through the issue service."""

from datetime import datetime

from sqlmodel import select

from trackr.constants import ACTIVITY_FIELD_CHANGED
from trackr.models import IssueActivity
from trackr.services.issues import create_issue, update_issue_status

CLOCK = datetime(2026, 9, 1, 12, 0, 0)
LATER = datetime(2026, 9, 2, 15, 30, 0)


def _create_open(session, *, now=CLOCK):
    result = create_issue(
        session,
        {
            "title": "Lifecycle issue",
            "description": "Status path",
            "status": "Open",
            "priority": "Medium",
            "category": "General",
            "assignee": "",
        },
        now=now,
    )
    session.commit()
    assert result.status == "created" and result.issue is not None
    return result.issue


def _activities(session, issue_id: int) -> list[IssueActivity]:
    return list(
        session.exec(
            select(IssueActivity).where(IssueActivity.issue_id == issue_id)
        ).all()
    )


def test_open_to_in_progress(session):
    issue = _create_open(session)
    result = update_issue_status(session, issue.id, "In Progress", now=LATER)
    session.commit()
    session.refresh(issue)
    assert result.status == "updated"
    assert issue.status == "In Progress"
    assert issue.resolved_at is None
    assert issue.updated_at == LATER
    changes = [row for row in _activities(session, issue.id) if row.event_type == ACTIVITY_FIELD_CHANGED]
    assert len(changes) == 1
    assert changes[0].old_value == "Open"
    assert changes[0].new_value == "In Progress"


def test_open_to_resolved(session):
    issue = _create_open(session)
    result = update_issue_status(session, issue.id, "Resolved", now=LATER)
    session.commit()
    session.refresh(issue)
    assert result.status == "updated"
    assert issue.resolved_at == LATER
    assert issue.updated_at == LATER


def test_in_progress_to_resolved(session):
    issue = _create_open(session)
    update_issue_status(session, issue.id, "In Progress", now=LATER)
    session.commit()
    third = datetime(2026, 9, 3, 9, 0, 0)
    result = update_issue_status(session, issue.id, "Resolved", now=third)
    session.commit()
    session.refresh(issue)
    assert result.status == "updated"
    assert issue.resolved_at == third


def test_resolved_to_open(session):
    issue = _create_open(session)
    update_issue_status(session, issue.id, "Resolved", now=LATER)
    session.commit()
    result = update_issue_status(session, issue.id, "Open", now=datetime(2026, 9, 4, 8, 0, 0))
    session.commit()
    session.refresh(issue)
    assert result.status == "updated"
    assert issue.status == "Open"
    assert issue.resolved_at is None


def test_resolved_to_in_progress(session):
    issue = _create_open(session)
    update_issue_status(session, issue.id, "Resolved", now=LATER)
    session.commit()
    result = update_issue_status(session, issue.id, "In Progress", now=datetime(2026, 9, 5, 8, 0, 0))
    session.commit()
    session.refresh(issue)
    assert result.status == "updated"
    assert issue.status == "In Progress"
    assert issue.resolved_at is None


def test_same_status_is_noop(session):
    issue = _create_open(session)
    before_updated = issue.updated_at
    before_count = len(_activities(session, issue.id))
    result = update_issue_status(session, issue.id, "Open", now=LATER)
    session.commit()
    session.refresh(issue)
    assert result.status == "unchanged"
    assert issue.updated_at == before_updated
    assert issue.resolved_at is None
    assert len(_activities(session, issue.id)) == before_count


def test_invalid_status_rejected(session):
    issue = _create_open(session)
    result = update_issue_status(session, issue.id, "Unresolved")
    assert result.status == "invalid"
    session.refresh(issue)
    assert issue.status == "Open"
    assert issue.resolved_at is None


def test_status_missing_issue(session):
    result = update_issue_status(session, 999, "Open")
    assert result.status == "missing"
