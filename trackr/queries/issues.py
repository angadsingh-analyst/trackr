"""Issue selection, filter, search, and sort statements."""

from __future__ import annotations

from sqlmodel import case, exists, or_, select

from trackr.constants import (
    FILTER_ALL,
    FILTER_UNASSIGNED,
    FILTER_UNRESOLVED,
    PRIORITY_SORT_ORDER,
    SCOPE_ACTIVE,
    SCOPE_ARCHIVED,
    SORT_DUE_DATE,
)
from trackr.issue_search import search_match_clause, search_relevance_clause
from trackr.models import Issue, IssueTag


def issue_scope_clause(scope_filter: str):
    """Active: archived_at IS NULL. Archived: archived_at IS NOT NULL."""
    if scope_filter == SCOPE_ARCHIVED:
        return Issue.archived_at.is_not(None)
    return Issue.archived_at.is_(None)


def active_issue_clause():
    """Current-workspace rows. Historical analytics must not use this."""
    return issue_scope_clause(SCOPE_ACTIVE)


def scope_exists_statement(scope_filter: str):
    """Existence check for the current archive scope, ignoring other filters."""
    return select(Issue.id).where(issue_scope_clause(scope_filter)).limit(1)


def filtered_issue_statement(
    search_query: str,
    status_filter: str,
    priority_filter: str,
    category_filter: str,
    assignee_filter: str,
    tag_filter: int | None,
    sort_option: str,
    scope_filter: str = SCOPE_ACTIVE,
):
    """Build a parameterized Issue query from filter state. No I/O."""
    statement = select(Issue).where(issue_scope_clause(scope_filter))
    query = search_query.strip()
    if query:
        match = search_match_clause(Issue.title, Issue.description, query)
        if match is not None:
            statement = statement.where(match)
    if status_filter == FILTER_UNRESOLVED:
        statement = statement.where(Issue.status != "Resolved")
    elif status_filter != FILTER_ALL:
        statement = statement.where(Issue.status == status_filter)
    if priority_filter != FILTER_ALL:
        statement = statement.where(Issue.priority == priority_filter)
    if category_filter != FILTER_ALL:
        statement = statement.where(Issue.category == category_filter)
    if assignee_filter == FILTER_UNASSIGNED:
        statement = statement.where(
            or_(Issue.assignee.is_(None), Issue.assignee == "")
        )
    if tag_filter is not None:
        statement = statement.where(
            exists().where(
                IssueTag.issue_id == Issue.id,
                IssueTag.tag_id == tag_filter,
            )
        )

    if sort_option == "Oldest":
        sort_columns = (Issue.created_at.asc(),)
    elif sort_option == "Recently Updated":
        sort_columns = (Issue.updated_at.desc(),)
    elif sort_option == "Priority":
        priority_rank = case(
            *[
                (Issue.priority == name, index)
                for index, name in enumerate(PRIORITY_SORT_ORDER)
            ],
            else_=len(PRIORITY_SORT_ORDER),
        )
        sort_columns = (priority_rank, Issue.created_at.desc())
    elif sort_option == SORT_DUE_DATE:
        undated = case((Issue.due_date.is_(None), 1), else_=0)
        sort_columns = (undated.asc(), Issue.due_date.asc(), Issue.created_at.desc())
    else:
        sort_columns = (Issue.created_at.desc(),)

    if query:
        return statement.order_by(
            search_relevance_clause(Issue.title, query),
            *sort_columns,
        )
    return statement.order_by(*sort_columns)
