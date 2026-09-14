"""Batch-load related Issues with direction-correct grouping. Session is injected."""

from __future__ import annotations

from typing import TypedDict

from sqlmodel import Session, select

from trackr.constants import RELATION_DISPLAY_KEYS
from trackr.issue_relations import relation_display_key
from trackr.models import Issue, IssueRelation


class RelatedIssueRow(TypedDict):
    """One related Issue as shown on Detail."""

    relation_id: int
    issue_id: int
    title: str
    status: str
    group: str
    is_archived: bool


def _issues_by_ids(session: Session, issue_ids: set[int]) -> dict[int, Issue]:
    if not issue_ids:
        return {}
    rows = session.exec(select(Issue).where(Issue.id.in_(list(issue_ids)))).all()
    return {issue.id: issue for issue in rows if issue.id is not None}


def relations_for_issue(session: Session, issue_id: int) -> list[RelatedIssueRow]:
    """Incoming and outgoing relations for one Issue, hydrated in two queries."""
    edges = list(
        session.exec(
            select(IssueRelation).where(
                (IssueRelation.source_issue_id == issue_id)
                | (IssueRelation.target_issue_id == issue_id)
            )
        ).all()
    )
    other_ids: set[int] = set()
    for edge in edges:
        other_id = (
            edge.target_issue_id
            if edge.source_issue_id == issue_id
            else edge.source_issue_id
        )
        other_ids.add(other_id)
    issues = _issues_by_ids(session, other_ids)
    rows: list[RelatedIssueRow] = []
    for edge in edges:
        viewer_is_source = edge.source_issue_id == issue_id
        other_id = edge.target_issue_id if viewer_is_source else edge.source_issue_id
        other = issues.get(other_id)
        if other is None or edge.id is None:
            continue
        rows.append(
            {
                "relation_id": edge.id,
                "issue_id": other_id,
                "title": other.title,
                "status": other.status,
                "group": relation_display_key(
                    edge.relation_type, viewer_is_source=viewer_is_source
                ),
                "is_archived": other.archived_at is not None,
            }
        )
    group_order = {key: index for index, key in enumerate(RELATION_DISPLAY_KEYS)}
    rows.sort(
        key=lambda row: (
            group_order.get(row["group"], 99),
            row["title"].casefold(),
            row["issue_id"],
        )
    )
    return rows
