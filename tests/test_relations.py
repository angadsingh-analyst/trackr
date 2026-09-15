"""IssueRelation service, queries, activity, and delete cleanup."""

from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from trackr.activity import to_activity_row
from trackr.constants import (
    ACTIVITY_RELATION_ADDED,
    ACTIVITY_RELATION_REMOVED,
    RELATION_BLOCKS,
    RELATION_DISPLAY_BLOCKED_BY,
    RELATION_DISPLAY_BLOCKS,
    RELATION_DISPLAY_DUPLICATED_BY,
    RELATION_DISPLAY_DUPLICATES,
    RELATION_DISPLAY_RELATES_TO,
    RELATION_DUPLICATES,
    RELATION_RELATES_TO,
)
from trackr.models import Issue, IssueActivity, IssueRelation
from trackr.queries.relations import relations_for_issue
from trackr.services.issues import archive_issue, create_issue, delete_issue
from trackr.services.relations import create_issue_relation, remove_issue_relation

CLOCK = datetime(2026, 8, 1, 10, 0, 0)
LATER = datetime(2026, 8, 2, 11, 0, 0)
VALID = {
    "title": "Alpha",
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


def test_blocks_and_blocked_by_inverse(session):
    source = _issue(session, "Blocker")
    target = _issue(session, "Blocked")
    result = create_issue_relation(
        session, source.id, target.id, RELATION_BLOCKS, now=LATER
    )
    session.commit()
    assert result.status == "created"
    source = session.get(Issue, source.id)
    target = session.get(Issue, target.id)
    assert source.updated_at == LATER
    assert target.updated_at == LATER
    source_rows = relations_for_issue(session, source.id)
    target_rows = relations_for_issue(session, target.id)
    assert source_rows[0]["group"] == RELATION_DISPLAY_BLOCKS
    assert source_rows[0]["issue_id"] == target.id
    assert target_rows[0]["group"] == RELATION_DISPLAY_BLOCKED_BY
    assert target_rows[0]["issue_id"] == source.id
    activity = list(session.exec(select(IssueActivity)).all())
    added = [row for row in activity if row.event_type == ACTIVITY_RELATION_ADDED]
    assert {row.issue_id for row in added} == {source.id, target.id}
    by_issue = {row.issue_id: row for row in added}
    assert by_issue[source.id].field_name == RELATION_DISPLAY_BLOCKS
    assert by_issue[source.id].new_value == f"#{target.id} — Blocked"
    assert by_issue[target.id].field_name == RELATION_DISPLAY_BLOCKED_BY
    assert by_issue[target.id].new_value == f"#{source.id} — Blocker"
    display = to_activity_row(by_issue[source.id], lambda value: "")
    assert display["summary"] == f"Relation added: blocks #{target.id} — Blocked"
    assert display["show_values"] is False


def test_relates_to_canonical_duplicate(session):
    first = _issue(session, "One")
    second = _issue(session, "Two")
    created = create_issue_relation(
        session, second.id, first.id, RELATION_RELATES_TO, now=LATER
    )
    session.commit()
    assert created.status == "created"
    assert created.relation.source_issue_id == min(first.id, second.id)
    assert created.relation.target_issue_id == max(first.id, second.id)
    again = create_issue_relation(
        session, first.id, second.id, RELATION_RELATES_TO, now=LATER
    )
    assert again.status == "unchanged"
    rows = list(session.exec(select(IssueRelation)).all())
    assert len(rows) == 1
    groups = {row["group"] for row in relations_for_issue(session, first.id)}
    assert groups == {RELATION_DISPLAY_RELATES_TO}


def test_duplicates_and_directed_reverse_allowed(session):
    original = _issue(session, "Original")
    copy = _issue(session, "Copy")
    first = create_issue_relation(
        session, copy.id, original.id, RELATION_DUPLICATES, now=LATER
    )
    session.commit()
    assert first.status == "created"
    reverse = create_issue_relation(
        session, original.id, copy.id, RELATION_DUPLICATES, now=LATER
    )
    session.commit()
    assert reverse.status == "created"
    assert len(list(session.exec(select(IssueRelation)).all())) == 2
    copy_rows = relations_for_issue(session, copy.id)
    original_rows = relations_for_issue(session, original.id)
    assert any(row["group"] == RELATION_DISPLAY_DUPLICATES for row in copy_rows)
    assert any(row["group"] == RELATION_DISPLAY_DUPLICATED_BY for row in original_rows)


def test_directed_reverse_blocks_allowed(session):
    first = _issue(session, "A")
    second = _issue(session, "B")
    assert (
        create_issue_relation(session, first.id, second.id, RELATION_BLOCKS).status
        == "created"
    )
    session.commit()
    assert (
        create_issue_relation(session, second.id, first.id, RELATION_BLOCKS).status
        == "created"
    )
    session.commit()
    assert len(list(session.exec(select(IssueRelation)).all())) == 2


def test_duplicate_exact_relation(session):
    first = _issue(session, "A")
    second = _issue(session, "B")
    create_issue_relation(session, first.id, second.id, RELATION_BLOCKS, now=LATER)
    session.commit()
    again = create_issue_relation(
        session, first.id, second.id, RELATION_BLOCKS, now=LATER
    )
    assert again.status == "unchanged"
    added = list(
        session.exec(
            select(IssueActivity).where(
                IssueActivity.event_type == ACTIVITY_RELATION_ADDED
            )
        ).all()
    )
    assert len(added) == 2


def test_self_relation_and_invalid_type(session):
    issue = _issue(session, "Solo")
    assert (
        create_issue_relation(session, issue.id, issue.id, RELATION_BLOCKS).status
        == "invalid"
    )
    assert create_issue_relation(session, issue.id, issue.id, "depends").status == (
        "invalid"
    )


def test_missing_and_archived_endpoints(session):
    active = _issue(session, "Active")
    other = _issue(session, "Other")
    assert (
        create_issue_relation(session, active.id, 404, RELATION_BLOCKS).status
        == "missing"
    )
    archive_issue(session, other.id, now=LATER)
    session.commit()
    assert (
        create_issue_relation(session, active.id, other.id, RELATION_BLOCKS).status
        == "invalid_state"
    )
    assert (
        create_issue_relation(session, other.id, active.id, RELATION_BLOCKS).status
        == "invalid_state"
    )


def test_remove_relation(session):
    source = _issue(session, "Source")
    target = _issue(session, "Target")
    created = create_issue_relation(
        session, source.id, target.id, RELATION_BLOCKS, now=CLOCK
    )
    session.commit()
    removed = remove_issue_relation(session, created.relation.id, now=LATER)
    session.commit()
    assert removed.status == "removed"
    assert session.exec(select(IssueRelation)).first() is None
    source = session.get(Issue, source.id)
    target = session.get(Issue, target.id)
    assert source.updated_at == LATER
    assert target.updated_at == LATER
    removed_events = list(
        session.exec(
            select(IssueActivity).where(
                IssueActivity.event_type == ACTIVITY_RELATION_REMOVED
            )
        ).all()
    )
    assert len(removed_events) == 2
    assert remove_issue_relation(session, created.relation.id).status == "missing"


def test_remove_rejected_when_archived(session):
    source = _issue(session, "Source")
    target = _issue(session, "Target")
    created = create_issue_relation(
        session, source.id, target.id, RELATION_BLOCKS, now=CLOCK
    )
    session.commit()
    archive_issue(session, source.id, now=LATER)
    session.commit()
    assert (
        remove_issue_relation(session, created.relation.id).status == "invalid_state"
    )
    assert session.get(IssueRelation, created.relation.id) is not None


def test_create_relation_uniqueness_race(session, monkeypatch):
    source = _issue(session, "Source")
    target = _issue(session, "Target")
    create_issue_relation(session, source.id, target.id, RELATION_BLOCKS, now=CLOCK)
    session.commit()
    calls = {"n": 0}
    real = __import__(
        "trackr.services.relations", fromlist=["_find_relation"]
    )._find_relation

    def fake(session, source_issue_id, target_issue_id, relation_type):
        calls["n"] += 1
        if calls["n"] == 1:
            return None
        return real(session, source_issue_id, target_issue_id, relation_type)

    monkeypatch.setattr("trackr.services.relations._find_relation", fake)
    result = create_issue_relation(
        session, source.id, target.id, RELATION_BLOCKS, now=LATER
    )
    assert result.status == "unchanged"
    assert len(list(session.exec(select(IssueRelation)).all())) == 1


def test_permanent_delete_cleans_relations_including_archived_survivor(session):
    source = _issue(session, "Source")
    target = _issue(session, "Target")
    create_issue_relation(session, source.id, target.id, RELATION_BLOCKS, now=CLOCK)
    session.commit()
    archive_issue(session, source.id, now=LATER)
    archive_issue(session, target.id, now=LATER)
    session.commit()
    deleted_id = source.id
    result = delete_issue(session, source.id, now=datetime(2026, 8, 3, 9, 0, 0))
    session.commit()
    assert result.status == "deleted"
    assert session.get(Issue, deleted_id) is None
    assert list(session.exec(select(IssueRelation)).all()) == []
    survivor = session.get(Issue, target.id)
    assert survivor is not None
    assert survivor.updated_at == datetime(2026, 8, 3, 9, 0, 0)
    removed = list(
        session.exec(
            select(IssueActivity).where(
                IssueActivity.issue_id == target.id,
                IssueActivity.event_type == ACTIVITY_RELATION_REMOVED,
            )
        ).all()
    )
    assert len(removed) == 1
    assert removed[0].old_value == f"#{deleted_id} — Source"
    display = to_activity_row(removed[0], lambda value: "")
    assert "Relation removed: blocked by" in display["summary"]
    assert session.get(Issue, deleted_id) is None


def test_unique_constraint_rejects_duplicate_row(session):
    source = _issue(session, "A")
    target = _issue(session, "B")
    session.add(
        IssueRelation(
            source_issue_id=source.id,
            target_issue_id=target.id,
            relation_type=RELATION_BLOCKS,
            created_at=CLOCK,
        )
    )
    session.commit()
    session.add(
        IssueRelation(
            source_issue_id=source.id,
            target_issue_id=target.id,
            relation_type=RELATION_BLOCKS,
            created_at=LATER,
        )
    )
    try:
        session.commit()
        raise AssertionError("expected unique constraint")
    except IntegrityError:
        session.rollback()


def test_archived_related_issue_still_displayed(session):
    source = _issue(session, "Active")
    target = _issue(session, "Later archived")
    create_issue_relation(session, source.id, target.id, RELATION_RELATES_TO, now=CLOCK)
    session.commit()
    archive_issue(session, target.id, now=LATER)
    session.commit()
    rows = relations_for_issue(session, source.id)
    assert rows[0]["is_archived"] is True
    assert rows[0]["title"] == "Later archived"


def test_demo_seed_graph_invariants(seeded_session):
    from trackr.constants import RELATION_RELATES_TO
    from trackr.demo_data import DEMO_ISSUE_PARENTS, DEMO_ISSUE_RELATIONS
    from trackr.models import Issue, IssueActivity, IssueRelation

    issues = list(seeded_session.exec(select(Issue)).all())
    relations = list(seeded_session.exec(select(IssueRelation)).all())
    activity = list(seeded_session.exec(select(IssueActivity)).all())
    parented = [issue for issue in issues if issue.parent_issue_id is not None]
    assert len(issues) == 30
    assert len(relations) == 7
    assert len(parented) == 5
    assert len(activity) == 102
    assert {(issue.id, issue.parent_issue_id) for issue in parented} == set(
        DEMO_ISSUE_PARENTS
    )
    assert {
        (row.id, row.source_issue_id, row.target_issue_id, row.relation_type)
        for row in relations
    } == set(DEMO_ISSUE_RELATIONS)
    assert all(row.source_issue_id != row.target_issue_id for row in relations)
    by_id = {issue.id: issue for issue in issues}
    for issue in parented:
        parent = by_id[issue.parent_issue_id]
        assert parent.parent_issue_id is None
        assert issue.id != issue.parent_issue_id
    children_of = {}
    for issue in parented:
        children_of.setdefault(issue.parent_issue_id, []).append(issue.id)
    assert all(len(child_ids) >= 1 for child_ids in children_of.values())
    for row in relations:
        if row.relation_type == RELATION_RELATES_TO:
            assert row.source_issue_id < row.target_issue_id
    archived_relation = next(
        row for row in relations if row.source_issue_id == 7 and row.target_issue_id == 29
    )
    assert archived_relation.relation_type == RELATION_RELATES_TO
    assert by_id[29].archived_at is not None
    assert [row.id for row in sorted(relations, key=lambda item: item.id)] == list(
        range(1, 8)
    )
