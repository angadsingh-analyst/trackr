"""CRUD and domain-invariant checks for the issue service."""

from datetime import datetime

from sqlmodel import select

from trackr.constants import (
    ACTIVITY_ARCHIVED,
    ACTIVITY_CREATED,
    ACTIVITY_FIELD_CHANGED,
    ACTIVITY_RESTORED,
)
from trackr.models import Issue, IssueActivity
from trackr.services.issues import (
    archive_issue,
    create_issue,
    delete_issue,
    restore_issue,
    update_issue,
    update_issue_status,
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
    assert result.issue.archived_at is None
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


def test_delete_active_is_rejected(session):
    created = create_issue(session, VALID, now=CLOCK)
    session.commit()
    issue_id = created.issue.id
    result = delete_issue(session, issue_id)
    session.commit()
    assert result.status == "invalid_state"
    assert session.get(Issue, issue_id) is not None


def test_delete_archived_removes_issue_and_activity(session):
    created = create_issue(session, VALID, now=CLOCK)
    session.commit()
    issue_id = created.issue.id
    archive_issue(session, issue_id, now=LATER)
    session.commit()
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


def _form_for(issue: Issue) -> dict:
    return {
        "title": issue.title,
        "description": issue.description,
        "status": issue.status,
        "priority": issue.priority,
        "category": issue.category,
        "assignee": issue.assignee or "",
    }


def test_archive_open_in_progress_and_resolved(session):
    for status in ("Open", "In Progress", "Resolved"):
        created = create_issue(
            session,
            {**VALID, "title": f"Archive {status}", "status": "Open"},
            now=CLOCK,
        )
        session.commit()
        issue = created.issue
        if status != "Open":
            update_issue_status(session, issue.id, status, now=CLOCK)
            session.commit()
            session.refresh(issue)
        previous_status = issue.status
        previous_resolved = issue.resolved_at
        previous_priority = issue.priority
        previous_category = issue.category
        previous_assignee = issue.assignee
        before_activity = len(
            list(session.exec(select(IssueActivity).where(IssueActivity.issue_id == issue.id)).all())
        )
        result = archive_issue(session, issue.id, now=LATER)
        session.commit()
        session.refresh(issue)
        assert result.status == "archived"
        assert issue.archived_at == LATER
        assert issue.updated_at == LATER
        assert issue.status == previous_status
        assert issue.resolved_at == previous_resolved
        assert issue.priority == previous_priority
        assert issue.category == previous_category
        assert issue.assignee == previous_assignee
        rows = list(
            session.exec(select(IssueActivity).where(IssueActivity.issue_id == issue.id)).all()
        )
        archived_rows = [row for row in rows if row.event_type == ACTIVITY_ARCHIVED]
        assert len(rows) == before_activity + 1
        assert len(archived_rows) == 1
        assert archived_rows[0].old_value is None
        assert archived_rows[0].new_value is None


def test_archive_already_archived_is_unchanged(session):
    created = create_issue(session, VALID, now=CLOCK)
    session.commit()
    archive_issue(session, created.issue.id, now=LATER)
    session.commit()
    session.refresh(created.issue)
    result = archive_issue(session, created.issue.id, now=datetime(2026, 8, 3, 9, 0, 0))
    session.commit()
    session.refresh(created.issue)
    assert result.status == "unchanged"
    assert created.issue.archived_at == LATER
    assert created.issue.updated_at == LATER
    archived_rows = [
        row
        for row in session.exec(select(IssueActivity)).all()
        if row.event_type == ACTIVITY_ARCHIVED
    ]
    assert len(archived_rows) == 1


def test_archive_missing(session):
    assert archive_issue(session, 404).status == "missing"


def test_restore_archived_open_and_resolved(session):
    for status in ("Open", "Resolved"):
        created = create_issue(
            session,
            {**VALID, "title": f"Restore {status}", "status": status},
            now=CLOCK,
        )
        session.commit()
        archive_issue(session, created.issue.id, now=LATER)
        session.commit()
        session.refresh(created.issue)
        previous_status = created.issue.status
        previous_resolved = created.issue.resolved_at
        restore_at = datetime(2026, 8, 3, 12, 0, 0)
        result = restore_issue(session, created.issue.id, now=restore_at)
        session.commit()
        session.refresh(created.issue)
        assert result.status == "restored"
        assert created.issue.archived_at is None
        assert created.issue.updated_at == restore_at
        assert created.issue.status == previous_status
        assert created.issue.resolved_at == previous_resolved
        restored_rows = [
            row
            for row in session.exec(
                select(IssueActivity).where(IssueActivity.issue_id == created.issue.id)
            ).all()
            if row.event_type == ACTIVITY_RESTORED
        ]
        assert len(restored_rows) == 1


def test_restore_already_active_is_unchanged(session):
    created = create_issue(session, VALID, now=CLOCK)
    session.commit()
    result = restore_issue(session, created.issue.id, now=LATER)
    session.commit()
    session.refresh(created.issue)
    assert result.status == "unchanged"
    assert created.issue.archived_at is None
    assert created.issue.updated_at == CLOCK
    assert (
        len(
            [
                row
                for row in session.exec(select(IssueActivity)).all()
                if row.event_type == ACTIVITY_RESTORED
            ]
        )
        == 0
    )


def test_restore_missing(session):
    assert restore_issue(session, 404).status == "missing"


def test_update_and_status_rejected_when_archived(session):
    created = create_issue(session, VALID, now=CLOCK)
    session.commit()
    archive_issue(session, created.issue.id, now=LATER)
    session.commit()
    session.refresh(created.issue)
    edit = update_issue(
        session,
        created.issue.id,
        {**_form_for(created.issue), "title": "Should not apply"},
        now=datetime(2026, 8, 4, 8, 0, 0),
    )
    status_result = update_issue_status(
        session, created.issue.id, "In Progress", now=datetime(2026, 8, 4, 8, 0, 0)
    )
    session.commit()
    session.refresh(created.issue)
    assert edit.status == "invalid_state"
    assert status_result.status == "invalid_state"
    assert created.issue.title == VALID["title"]
    assert created.issue.status == "Open"
    assert created.issue.archived_at == LATER
    assert created.issue.updated_at == LATER
