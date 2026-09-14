"""Parent/subtask service, progress, archive, and delete behavior."""

from datetime import datetime

from sqlmodel import select

from trackr.activity import to_activity_row
from trackr.components.subtask_list import subtask_remove_available
from trackr.constants import (
    ACTIVITY_PARENT_REMOVED,
    ACTIVITY_PARENT_SET,
    ACTIVITY_SUBTASK_ADDED,
    ACTIVITY_SUBTASK_REMOVED,
)
from trackr.models import Issue, IssueActivity
from trackr.queries.subtasks import (
    parent_for_issue,
    subtask_progress,
    subtasks_for_issue,
)
from trackr.services.issues import (
    archive_issue,
    create_issue,
    delete_issue,
    restore_issue,
    update_issue_status,
)
from trackr.services.subtasks import (
    parent_change_candidates,
    set_issue_parent,
    subtask_link_candidates,
)

CLOCK = datetime(2026, 8, 1, 10, 0, 0)
LATER = datetime(2026, 8, 2, 11, 0, 0)
THIRD = datetime(2026, 8, 3, 12, 0, 0)
VALID = {
    "title": "Parent",
    "description": "",
    "status": "Open",
    "priority": "High",
    "category": "Backend",
    "assignee": "Priya Shah",
}


def _issue(session, title: str, *, now=CLOCK, **overrides) -> Issue:
    result = create_issue(session, {**VALID, "title": title, **overrides}, now=now)
    session.commit()
    assert result.issue is not None
    return result.issue


def test_set_and_clear_parent(session):
    parent = _issue(session, "Parent")
    child = _issue(session, "Child")
    result = set_issue_parent(session, child.id, parent.id, now=LATER)
    session.commit()
    assert result.status == "updated"
    child = session.get(Issue, child.id)
    parent = session.get(Issue, parent.id)
    assert child.parent_issue_id == parent.id
    assert child.updated_at == LATER
    assert parent.updated_at == LATER
    assert parent_for_issue(session, child)["id"] == parent.id
    children = subtasks_for_issue(session, parent.id)
    assert [row["id"] for row in children] == [child.id]
    added = list(
        session.exec(
            select(IssueActivity).where(
                IssueActivity.event_type.in_(
                    (ACTIVITY_PARENT_SET, ACTIVITY_SUBTASK_ADDED)
                )
            )
        ).all()
    )
    assert len(added) == 2
    child_event = next(row for row in added if row.issue_id == child.id)
    parent_event = next(row for row in added if row.issue_id == parent.id)
    assert to_activity_row(child_event, lambda value: "")["summary"] == (
        f"Parent set: #{parent.id} — Parent"
    )
    assert to_activity_row(parent_event, lambda value: "")["summary"] == (
        f"Subtask added: #{child.id} — Child"
    )
    assert to_activity_row(child_event, lambda value: "")["show_values"] is False
    cleared = set_issue_parent(session, child.id, None, now=THIRD)
    session.commit()
    assert cleared.status == "updated"
    child = session.get(Issue, child.id)
    parent = session.get(Issue, parent.id)
    assert child.parent_issue_id is None
    assert child.updated_at == THIRD
    assert parent.updated_at == THIRD


def test_unchanged_parent(session):
    parent = _issue(session, "Parent")
    child = _issue(session, "Child")
    set_issue_parent(session, child.id, parent.id, now=LATER)
    session.commit()
    again = set_issue_parent(session, child.id, parent.id, now=THIRD)
    assert again.status == "unchanged"
    child = session.get(Issue, child.id)
    assert child.updated_at == LATER


def test_reparent_four_events(session):
    first = _issue(session, "First parent")
    second = _issue(session, "Second parent")
    child = _issue(session, "Child")
    set_issue_parent(session, child.id, first.id, now=LATER)
    session.commit()
    result = set_issue_parent(session, child.id, second.id, now=THIRD)
    session.commit()
    assert result.status == "updated"
    child = session.get(Issue, child.id)
    first = session.get(Issue, first.id)
    second = session.get(Issue, second.id)
    assert child.parent_issue_id == second.id
    assert child.updated_at == THIRD
    assert first.updated_at == THIRD
    assert second.updated_at == THIRD
    events = list(
        session.exec(
            select(IssueActivity)
            .where(IssueActivity.created_at == THIRD)
            .order_by(IssueActivity.id)
        ).all()
    )
    kinds = [(row.issue_id, row.event_type, row.old_value, row.new_value) for row in events]
    assert kinds == [
        (child.id, ACTIVITY_PARENT_REMOVED, f"#{first.id} — First parent", None),
        (first.id, ACTIVITY_SUBTASK_REMOVED, f"#{child.id} — Child", None),
        (child.id, ACTIVITY_PARENT_SET, None, f"#{second.id} — Second parent"),
        (second.id, ACTIVITY_SUBTASK_ADDED, None, f"#{child.id} — Child"),
    ]


def test_self_parent_and_missing(session):
    issue = _issue(session, "Solo")
    assert set_issue_parent(session, issue.id, issue.id).status == "invalid"
    assert set_issue_parent(session, issue.id, 404).status == "missing"
    assert set_issue_parent(session, 404, issue.id).status == "missing"


def test_archived_mutations_rejected(session):
    parent = _issue(session, "Parent")
    child = _issue(session, "Child")
    archive_issue(session, parent.id, now=LATER)
    session.commit()
    assert (
        set_issue_parent(session, child.id, parent.id).status == "invalid_state"
    )
    restore_issue(session, parent.id, now=THIRD)
    session.commit()
    archive_issue(session, child.id, now=THIRD)
    session.commit()
    assert (
        set_issue_parent(session, child.id, parent.id).status == "invalid_state"
    )


def test_depth_one_invariants(session):
    top = _issue(session, "Top")
    child = _issue(session, "Child")
    grandchild_ready = _issue(session, "Other")
    set_issue_parent(session, child.id, top.id, now=LATER)
    session.commit()
    nested = set_issue_parent(session, grandchild_ready.id, child.id, now=THIRD)
    assert nested.status == "invalid"
    other_parent = _issue(session, "Has children")
    leaf = _issue(session, "Leaf")
    set_issue_parent(session, leaf.id, other_parent.id, now=THIRD)
    session.commit()
    cannot_nest_parent = set_issue_parent(
        session, other_parent.id, top.id, now=THIRD
    )
    assert cannot_nest_parent.status == "invalid"


def test_create_issue_with_parent(session):
    parent = _issue(session, "Parent")
    created = create_issue(
        session,
        {**VALID, "title": "Born nested"},
        now=LATER,
        parent_issue_id=parent.id,
    )
    session.commit()
    assert created.status == "created"
    assert created.issue.parent_issue_id == parent.id
    events = list(
        session.exec(
            select(IssueActivity).where(IssueActivity.issue_id == created.issue.id)
        ).all()
    )
    assert any(row.event_type == ACTIVITY_PARENT_SET for row in events)


def test_create_issue_invalid_parent_creates_nothing(session):
    parent = _issue(session, "Parent")
    archive_issue(session, parent.id, now=LATER)
    session.commit()
    before = session.exec(select(Issue)).all()
    created = create_issue(
        session,
        {**VALID, "title": "Should fail"},
        now=THIRD,
        parent_issue_id=parent.id,
    )
    assert created.status == "invalid"
    session.rollback()
    after = session.exec(select(Issue)).all()
    assert {issue.title for issue in after} == {issue.title for issue in before}


def test_archive_preserves_parent_without_relation_activity(session):
    parent = _issue(session, "Parent")
    child = _issue(session, "Child")
    set_issue_parent(session, child.id, parent.id, now=LATER)
    session.commit()
    before = len(list(session.exec(select(IssueActivity)).all()))
    archive_issue(session, parent.id, now=THIRD)
    session.commit()
    child = session.get(Issue, child.id)
    assert child.parent_issue_id == parent.id
    assert child.archived_at is None
    restore_issue(session, parent.id, now=datetime(2026, 8, 4, 9, 0, 0))
    session.commit()
    child = session.get(Issue, child.id)
    assert child.parent_issue_id == parent.id
    extra = [
        row
        for row in session.exec(select(IssueActivity)).all()
        if row.event_type
        in {
            ACTIVITY_PARENT_SET,
            ACTIVITY_PARENT_REMOVED,
            ACTIVITY_SUBTASK_ADDED,
            ACTIVITY_SUBTASK_REMOVED,
        }
        and row.created_at >= THIRD
    ]
    assert extra == []
    assert len(list(session.exec(select(IssueActivity)).all())) >= before


def test_child_archive_does_not_archive_parent(session):
    parent = _issue(session, "Parent")
    child = _issue(session, "Child")
    set_issue_parent(session, child.id, parent.id, now=LATER)
    session.commit()
    archive_issue(session, child.id, now=THIRD)
    session.commit()
    parent = session.get(Issue, parent.id)
    assert parent.archived_at is None


def test_subtask_remove_action_hidden_for_archived_child(session):
    parent = _issue(session, "Parent")
    active = _issue(session, "Active child")
    archived = _issue(session, "Archived child")
    set_issue_parent(session, active.id, parent.id, now=LATER)
    set_issue_parent(session, archived.id, parent.id, now=LATER)
    session.commit()
    archive_issue(session, archived.id, now=THIRD)
    session.commit()
    parent = session.get(Issue, parent.id)
    assert parent.archived_at is None
    children = {row["title"]: row for row in subtasks_for_issue(session, parent.id)}
    assert children["Active child"]["is_archived"] is False
    assert children["Archived child"]["is_archived"] is True
    assert subtask_remove_available(
        parent_archived=False,
        child_archived=children["Active child"]["is_archived"],
    )
    assert not subtask_remove_available(
        parent_archived=False,
        child_archived=children["Archived child"]["is_archived"],
    )


def test_progress_excludes_archived_children(session):
    parent = _issue(session, "Parent")
    resolved = _issue(session, "Done", status="Resolved")
    open_child = _issue(session, "Open child")
    archived_resolved = _issue(session, "Old done", status="Resolved")
    set_issue_parent(session, resolved.id, parent.id, now=LATER)
    set_issue_parent(session, open_child.id, parent.id, now=LATER)
    set_issue_parent(session, archived_resolved.id, parent.id, now=LATER)
    session.commit()
    archive_issue(session, archived_resolved.id, now=THIRD)
    session.commit()
    children = subtasks_for_issue(session, parent.id)
    progress = subtask_progress(children)
    assert progress["total"] == 2
    assert progress["resolved"] == 1
    assert progress["summary"] == "1 of 2 subtasks resolved"
    assert any(row["is_archived"] for row in children)


def test_status_does_not_auto_resolve_parent(session):
    parent = _issue(session, "Parent")
    child = _issue(session, "Child")
    set_issue_parent(session, child.id, parent.id, now=LATER)
    session.commit()
    update_issue_status(session, child.id, "Resolved", now=THIRD)
    session.commit()
    parent = session.get(Issue, parent.id)
    assert parent.status == "Open"


def test_delete_parent_detaches_active_and_archived_children(session):
    parent = _issue(session, "Parent")
    active_child = _issue(session, "Active child")
    archived_child = _issue(session, "Archived child")
    set_issue_parent(session, active_child.id, parent.id, now=LATER)
    set_issue_parent(session, archived_child.id, parent.id, now=LATER)
    session.commit()
    archive_issue(session, archived_child.id, now=THIRD)
    archive_issue(session, parent.id, now=THIRD)
    session.commit()
    deleted_id = parent.id
    delete_issue(session, parent.id, now=datetime(2026, 8, 5, 8, 0, 0))
    session.commit()
    active_child = session.get(Issue, active_child.id)
    archived_child = session.get(Issue, archived_child.id)
    assert active_child.parent_issue_id is None
    assert archived_child.parent_issue_id is None
    removed = list(
        session.exec(
            select(IssueActivity).where(
                IssueActivity.event_type == ACTIVITY_PARENT_REMOVED
            )
        ).all()
    )
    assert {row.issue_id for row in removed} == {active_child.id, archived_child.id}
    assert all(f"#{deleted_id} — Parent" == row.old_value for row in removed)


def test_delete_child_updates_surviving_parent(session):
    parent = _issue(session, "Parent")
    child = _issue(session, "Child")
    set_issue_parent(session, child.id, parent.id, now=LATER)
    session.commit()
    archive_issue(session, child.id, now=THIRD)
    session.commit()
    deleted_id = child.id
    delete_issue(session, child.id, now=datetime(2026, 8, 5, 8, 0, 0))
    session.commit()
    parent = session.get(Issue, parent.id)
    assert parent.updated_at == datetime(2026, 8, 5, 8, 0, 0)
    removed = list(
        session.exec(
            select(IssueActivity).where(
                IssueActivity.issue_id == parent.id,
                IssueActivity.event_type == ACTIVITY_SUBTASK_REMOVED,
            )
        ).all()
    )
    assert len(removed) == 1
    assert removed[0].old_value == f"#{deleted_id} — Child"
    assert subtasks_for_issue(session, parent.id) == []


def test_clearing_already_top_level_is_unchanged(session):
    issue = _issue(session, "Solo")
    result = set_issue_parent(session, issue.id, None, now=LATER)
    assert result.status == "unchanged"
    assert session.get(Issue, issue.id).updated_at == CLOCK


def test_cannot_clear_parent_when_either_side_archived(session):
    parent = _issue(session, "Parent")
    child = _issue(session, "Child")
    set_issue_parent(session, child.id, parent.id, now=LATER)
    session.commit()
    archive_issue(session, parent.id, now=THIRD)
    session.commit()
    assert set_issue_parent(session, child.id, None).status == "invalid_state"
    restore_issue(session, parent.id, now=datetime(2026, 8, 4, 9, 0, 0))
    session.commit()
    archive_issue(session, child.id, now=datetime(2026, 8, 4, 10, 0, 0))
    session.commit()
    assert set_issue_parent(session, child.id, None).status == "invalid_state"


def test_link_candidates_exclude_invalid_depth_one_rows(session):
    parent = _issue(session, "Parent")
    other_parent = _issue(session, "Other parent")
    free = _issue(session, "Free")
    nested = _issue(session, "Already nested")
    with_child = _issue(session, "Has a child")
    leaf = _issue(session, "Leaf")
    archived = _issue(session, "Archived free")
    set_issue_parent(session, nested.id, other_parent.id, now=LATER)
    set_issue_parent(session, leaf.id, with_child.id, now=LATER)
    session.commit()
    archive_issue(session, archived.id, now=THIRD)
    session.commit()
    candidates = subtask_link_candidates(session, parent.id)
    assert {issue.id for issue in candidates} == {free.id}
    change = parent_change_candidates(session, nested.id)
    assert parent.id in {issue.id for issue in change}
    assert other_parent.id not in {issue.id for issue in change}
    assert nested.id not in {issue.id for issue in change}


def test_parent_for_issue_missing_and_archived_display(session):
    parent = _issue(session, "Parent")
    child = _issue(session, "Child")
    assert parent_for_issue(session, child) is None
    set_issue_parent(session, child.id, parent.id, now=LATER)
    session.commit()
    archive_issue(session, parent.id, now=THIRD)
    session.commit()
    child = session.get(Issue, child.id)
    row = parent_for_issue(session, child)
    assert row is not None
    assert row["is_archived"] is True
    assert row["title"] == "Parent"
