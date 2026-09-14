"""Canonical demo dataset invariants."""

from datetime import date, datetime

from trackr.constants import RELATION_RELATES_TO
from trackr.demo_data import (
    BANNED_TITLE_PHRASES,
    DEMO_DATA_VERSION,
    DEMO_ISSUE_PARENTS,
    DEMO_ISSUE_RELATIONS,
    DEMO_ISSUE_TAGS,
    DEMO_TAGS,
    DEMO_TEMPLATES,
    materialize,
    validate_dataset,
    was_reopened,
)


def test_version_and_size():
    assert DEMO_DATA_VERSION == "1.3"
    assert len(DEMO_TEMPLATES) == 30
    assert [template["id"] for template in DEMO_TEMPLATES] == list(range(1, 31))
    assert len(DEMO_TAGS) == 7
    assert len(DEMO_ISSUE_TAGS) == 24
    assert len(DEMO_ISSUE_PARENTS) == 5
    assert len(DEMO_ISSUE_RELATIONS) == 7
    assert set(DEMO_ISSUE_PARENTS) == {(16, 2), (26, 2), (9, 4), (15, 4), (8, 23)}
    assert [row[0] for row in DEMO_ISSUE_RELATIONS] == list(range(1, 8))


def test_materialize_fixed_anchor():
    issues = materialize(date(2026, 9, 14))
    validate_dataset(issues, anchor=date(2026, 9, 14))
    assert len(issues) == 30
    activity = 30 + sum(len(spec["events"]) for spec in issues)
    assert activity == 92
    assert sum(1 for spec in issues if was_reopened(spec["events"])) == 3
    archived = [spec for spec in issues if spec["archived_at"] is not None]
    assert {spec["id"] for spec in archived} == {29, 30}
    resolved_archived = next(spec for spec in archived if spec["id"] == 29)
    open_archived = next(spec for spec in archived if spec["id"] == 30)
    assert resolved_archived["status"] == "Resolved"
    assert resolved_archived["resolved_at"] is not None
    assert open_archived["status"] == "Open"
    assert open_archived["resolved_at"] is None
    assert open_archived["assignee"] is None
    for spec in archived:
        assert spec["created_at"] <= spec["archived_at"] <= spec["updated_at"]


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
    unresolved = [
        spec
        for spec in future
        if spec["status"] != "Resolved" and spec["archived_at"] is None
    ]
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


def test_demo_parents_and_relations_are_canonical():
    parent_of = {child_id: parent_id for child_id, parent_id in DEMO_ISSUE_PARENTS}
    assert len(parent_of) == 5
    assert 2 not in parent_of
    assert 4 not in parent_of
    assert 23 not in parent_of
    assert parent_of[16] == 2
    assert all(child_id != parent_id for child_id, parent_id in DEMO_ISSUE_PARENTS)
    assert all(parent_id not in parent_of for _, parent_id in DEMO_ISSUE_PARENTS)
    assert all(child_id not in {parent for _, parent in DEMO_ISSUE_PARENTS} for child_id, _ in DEMO_ISSUE_PARENTS)
    seen = set()
    for _rel_id, source_id, target_id, relation_type in DEMO_ISSUE_RELATIONS:
        assert source_id != target_id
        if relation_type == RELATION_RELATES_TO:
            assert source_id < target_id
        key = (source_id, target_id, relation_type)
        assert key not in seen
        seen.add(key)
