"""CRUD and domain-invariant checks for the issue service."""

from datetime import datetime

from sqlmodel import select

from trackr.constants import ACTIVITY_CREATED, ACTIVITY_FIELD_CHANGED
from trackr.models import Issue, IssueActivity
from trackr.services.issues import (
    create_issue,
    delete_issue,
    update_issue,
    validate_issue_form,
)

CLOCK = datetime(2026, 8, 1, 10, 0, 0)
LATER = datetime(2026, 8, 2, 11, 0, 0)

VALID = {
    "title": "Service issue",
    "description": "Body",
    "status": "Open",
    "priority": "High",
    "category": "Backend",
    "assignee": "Priya Shah",
}


def test_validate_rejects_blank_title():
    error, cleaned = validate_issue_form({**VALID, "title": "   "})
    assert error == "Title is required."
    assert cleaned is None


def test_create_issue_and_created_activity(session):
    result = create_issue(session, VALID, now=CLOCK)
    session.commit()
    assert result.status == "created"
    assert result.issue is not None
    assert result.issue.created_at == CLOCK
    assert result.issue.updated_at == CLOCK
    assert result.issue.resolved_at is None
    rows = list(session.exec(select(IssueActivity)).all())
    assert len(rows) == 1
    assert rows[0].event_type == ACTIVITY_CREATED


def test_create_resolved_sets_resolved_at(session):
    result = create_issue(session, {**VALID, "status": "Resolved"}, now=CLOCK)
    session.commit()
    assert result.issue is not None
    assert result.issue.resolved_at == CLOCK


def test_create_rejects_invalid_status(session):
    result = create_issue(session, {**VALID, "status": "Unresolved"}, now=CLOCK)
    assert result.status == "invalid"
    assert session.exec(select(Issue)).first() is None


def test_create_rejects_invalid_priority(session):
    result = create_issue(session, {**VALID, "priority": "Urgent"})
    assert result.status == "invalid"


def test_create_rejects_invalid_category(session):
    result = create_issue(session, {**VALID, "category": "Mobile"})
    assert result.status == "invalid"


def test_edit_one_field(session):
    created = create_issue(session, VALID, now=CLOCK)
    session.commit()
    issue_id = created.issue.id
    result = update_issue(
        session,
        issue_id,
        {**VALID, "title": "Renamed"},
        now=LATER,
    )
    session.commit()
    assert result.status == "updated"
    assert result.issue.title == "Renamed"
    assert result.issue.updated_at == LATER
    changes = [
        row
        for row in session.exec(select(IssueActivity)).all()
        if row.event_type == ACTIVITY_FIELD_CHANGED
    ]
    assert len(changes) == 1
    assert changes[0].field_name == "title"


def test_edit_multiple_fields(session):
    created = create_issue(session, VALID, now=CLOCK)
    session.commit()
    result = update_issue(
        session,
        created.issue.id,
        {**VALID, "priority": "Low", "assignee": "Noah Kim"},
        now=LATER,
    )
    session.commit()
    assert result.status == "updated"
    fields = {
        row.field_name
        for row in session.exec(select(IssueActivity)).all()
        if row.event_type == ACTIVITY_FIELD_CHANGED
    }
    assert fields == {"priority", "assignee"}


def test_no_change_edit(session):
    created = create_issue(session, VALID, now=CLOCK)
    session.commit()
    result = update_issue(session, created.issue.id, VALID, now=LATER)
    session.commit()
    session.refresh(created.issue)
    assert result.status == "unchanged"
    assert created.issue.updated_at == CLOCK
    assert (
        len(
            [
                row
                for row in session.exec(select(IssueActivity)).all()
                if row.event_type == ACTIVITY_FIELD_CHANGED
            ]
        )
        == 0
    )


def test_update_missing_issue(session):
    result = update_issue(session, 999, VALID)
    assert result.status == "missing"


def test_update_rejects_invalid_category(session):
    created = create_issue(session, VALID, now=CLOCK)
    session.commit()
    result = update_issue(
        session,
        created.issue.id,
        {**VALID, "category": "NotACategory"},
    )
    assert result.status == "invalid"
    session.refresh(created.issue)
    assert created.issue.category == "Backend"


def test_delete_removes_issue_and_activity(session):
    created = create_issue(session, VALID, now=CLOCK)
    session.commit()
    issue_id = created.issue.id
    result = delete_issue(session, issue_id)
    session.commit()
    assert result.status == "deleted"
    assert session.get(Issue, issue_id) is None
    leftover = list(
        session.exec(select(IssueActivity).where(IssueActivity.issue_id == issue_id)).all()
    )
    assert leftover == []


def test_delete_missing(session):
    assert delete_issue(session, 404).status == "missing"
