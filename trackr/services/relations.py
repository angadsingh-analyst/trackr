"""IssueRelation mutations. Session is injected; caller commits."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from trackr.constants import (
    ACTIVITY_RELATION_ADDED,
    ACTIVITY_RELATION_REMOVED,
)
from trackr.issue_relations import (
    canonicalize_relation_endpoints,
    is_relation_type,
    issue_snapshot,
    relation_display_key,
)
from trackr.models import Issue, IssueActivity, IssueRelation, utc_now


@dataclass(frozen=True)
class RelationResult:
    status: Literal["created", "unchanged", "missing", "invalid", "invalid_state"]
    relation: IssueRelation | None = None
    error: str | None = None


@dataclass(frozen=True)
class RemoveRelationResult:
    status: Literal["removed", "missing", "unchanged", "invalid_state"]


def _clock(now: datetime | None) -> datetime:
    return now if now is not None else utc_now()


def _is_archived(issue: Issue) -> bool:
    return issue.archived_at is not None


def _find_relation(
    session: Session,
    source_issue_id: int,
    target_issue_id: int,
    relation_type: str,
) -> IssueRelation | None:
    return session.exec(
        select(IssueRelation).where(
            IssueRelation.source_issue_id == source_issue_id,
            IssueRelation.target_issue_id == target_issue_id,
            IssueRelation.relation_type == relation_type,
        )
    ).first()


def _touch(issue: Issue, clock: datetime) -> None:
    issue.updated_at = clock


def _write_relation_activity(
    session: Session,
    *,
    viewer: Issue,
    other: Issue,
    relation_type: str,
    viewer_is_source: bool,
    event_type: str,
    clock: datetime,
) -> None:
    key = relation_display_key(relation_type, viewer_is_source=viewer_is_source)
    snapshot = issue_snapshot(other)
    session.add(
        IssueActivity(
            issue_id=viewer.id,
            event_type=event_type,
            field_name=key,
            new_value=snapshot if event_type == ACTIVITY_RELATION_ADDED else None,
            old_value=snapshot if event_type == ACTIVITY_RELATION_REMOVED else None,
            created_at=clock,
        )
    )


def _record_both_sides(
    session: Session,
    source: Issue,
    target: Issue,
    relation_type: str,
    event_type: str,
    clock: datetime,
) -> None:
    _touch(source, clock)
    _touch(target, clock)
    _write_relation_activity(
        session,
        viewer=source,
        other=target,
        relation_type=relation_type,
        viewer_is_source=True,
        event_type=event_type,
        clock=clock,
    )
    _write_relation_activity(
        session,
        viewer=target,
        other=source,
        relation_type=relation_type,
        viewer_is_source=False,
        event_type=event_type,
        clock=clock,
    )


def create_issue_relation(
    session: Session,
    source_issue_id: int,
    target_issue_id: int,
    relation_type: str,
    *,
    now: datetime | None = None,
) -> RelationResult:
    """Create a relation between two active Issues. Does not commit."""
    if not is_relation_type(relation_type):
        return RelationResult(status="invalid", error="Relation type is invalid.")
    if source_issue_id == target_issue_id:
        return RelationResult(
            status="invalid", error="An issue cannot relate to itself."
        )

    source = session.get(Issue, source_issue_id)
    target = session.get(Issue, target_issue_id)
    if source is None or target is None:
        return RelationResult(status="missing")
    if _is_archived(source) or _is_archived(target):
        return RelationResult(status="invalid_state")

    stored_source, stored_target = canonicalize_relation_endpoints(
        source_issue_id, target_issue_id, relation_type
    )
    existing = _find_relation(session, stored_source, stored_target, relation_type)
    if existing is not None:
        return RelationResult(status="unchanged", relation=existing)

    clock = _clock(now)
    relation = IssueRelation(
        source_issue_id=stored_source,
        target_issue_id=stored_target,
        relation_type=relation_type,
        created_at=clock,
    )
    try:
        with session.begin_nested():
            session.add(relation)
            session.flush()
    except IntegrityError:
        existing = _find_relation(
            session, stored_source, stored_target, relation_type
        )
        if existing is None:
            return RelationResult(
                status="invalid", error="Unable to create relation."
            )
        return RelationResult(status="unchanged", relation=existing)

    stored_source_issue = source if source.id == stored_source else target
    stored_target_issue = target if target.id == stored_target else source
    _record_both_sides(
        session,
        stored_source_issue,
        stored_target_issue,
        relation_type,
        ACTIVITY_RELATION_ADDED,
        clock,
    )
    session.flush()
    return RelationResult(status="created", relation=relation)


def remove_issue_relation(
    session: Session,
    relation_id: int,
    *,
    now: datetime | None = None,
) -> RemoveRelationResult:
    """Remove a relation when both Issues are active. Does not commit."""
    relation = session.get(IssueRelation, relation_id)
    if relation is None:
        return RemoveRelationResult(status="missing")
    source = session.get(Issue, relation.source_issue_id)
    target = session.get(Issue, relation.target_issue_id)
    if source is None or target is None:
        session.delete(relation)
        session.flush()
        return RemoveRelationResult(status="removed")
    if _is_archived(source) or _is_archived(target):
        return RemoveRelationResult(status="invalid_state")

    clock = _clock(now)
    _record_both_sides(
        session,
        source,
        target,
        relation.relation_type,
        ACTIVITY_RELATION_REMOVED,
        clock,
    )
    session.delete(relation)
    session.flush()
    return RemoveRelationResult(status="removed")


def cleanup_issue_relations(
    session: Session,
    deleted: Issue,
    *,
    now: datetime | None = None,
) -> None:
    """Remove relations for a permanently deleted Issue. Archived survivors allowed."""
    if deleted.id is None:
        return
    clock = _clock(now)
    edges = list(
        session.exec(
            select(IssueRelation).where(
                (IssueRelation.source_issue_id == deleted.id)
                | (IssueRelation.target_issue_id == deleted.id)
            )
        ).all()
    )
    for edge in edges:
        other_id = (
            edge.target_issue_id
            if edge.source_issue_id == deleted.id
            else edge.source_issue_id
        )
        other = session.get(Issue, other_id)
        if other is not None:
            viewer_is_source = edge.source_issue_id == other.id
            _touch(other, clock)
            _write_relation_activity(
                session,
                viewer=other,
                other=deleted,
                relation_type=edge.relation_type,
                viewer_is_source=viewer_is_source,
                event_type=ACTIVITY_RELATION_REMOVED,
                clock=clock,
            )
        session.delete(edge)
    session.flush()
