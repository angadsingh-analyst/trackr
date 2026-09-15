"""One-time copy of Issue, Tag, IssueTag, and IssueRelation rows from local SQLite to PostgreSQL.

Source is always trackr.db. Destination is DATABASE_URL.
Does not run on application startup.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from sqlalchemy import create_engine, func, text
from sqlmodel import Session, select

from trackr.models import Issue, IssueRelation, IssueTag, Milestone, Tag

SQLITE_PATH = Path(__file__).resolve().parent.parent / "trackr.db"
SQLITE_URL = f"sqlite:///{SQLITE_PATH}"


def _require_postgres_url() -> str:
    url = os.getenv("DATABASE_URL")
    if not url:
        print(
            "DATABASE_URL is not set. Run with:\n"
            "  uv run --env-file .env python -m trackr.migrate_sqlite_to_postgres",
            file=sys.stderr,
        )
        sys.exit(1)
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url.removeprefix("postgresql://")
    elif url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url.removeprefix("postgres://")
    if not url.startswith("postgresql+psycopg://"):
        print(
            "DATABASE_URL must be a PostgreSQL URL using postgresql+psycopg://.",
            file=sys.stderr,
        )
        sys.exit(1)
    return url


def _copy_issue(issue: Issue, parent_issue_id: int | None = None) -> Issue:
    return Issue(
        id=issue.id,
        title=issue.title,
        description=issue.description,
        status=issue.status,
        priority=issue.priority,
        category=issue.category,
        assignee=issue.assignee,
        created_at=issue.created_at,
        updated_at=issue.updated_at,
        resolved_at=issue.resolved_at,
        archived_at=issue.archived_at,
        due_date=issue.due_date,
        milestone_id=issue.milestone_id,
        parent_issue_id=parent_issue_id,
    )


def _copy_milestone(milestone: Milestone) -> Milestone:
    return Milestone(
        id=milestone.id,
        name=milestone.name,
        description=milestone.description,
        due_date=milestone.due_date,
        completed_at=milestone.completed_at,
        created_at=milestone.created_at,
        updated_at=milestone.updated_at,
    )


def _copy_tag(tag: Tag) -> Tag:
    return Tag(
        id=tag.id,
        name=tag.name,
        normalized_name=tag.normalized_name,
        created_at=tag.created_at,
    )


def migrate() -> None:
    """Copy SQLite issues and tags into empty PostgreSQL tables."""
    if not SQLITE_PATH.exists():
        print(f"SQLite database not found at {SQLITE_PATH}.", file=sys.stderr)
        sys.exit(1)

    postgres_url = _require_postgres_url()
    sqlite_engine = create_engine(SQLITE_URL)
    postgres_engine = create_engine(postgres_url)

    try:
        with Session(sqlite_engine) as sqlite_session:
            source_tags = list(sqlite_session.exec(select(Tag)).all())
            source_milestones = list(sqlite_session.exec(select(Milestone)).all())
            source_issues = list(sqlite_session.exec(select(Issue)).all())
            source_links = list(sqlite_session.exec(select(IssueTag)).all())
            source_relations = list(sqlite_session.exec(select(IssueRelation)).all())
            parent_ids = {
                issue.id: issue.parent_issue_id
                for issue in source_issues
                if issue.id is not None
            }

        with Session(postgres_engine) as postgres_session:
            existing_issues = (
                postgres_session.exec(select(func.count(Issue.id))).one() or 0
            )
            existing_tags = postgres_session.exec(select(func.count(Tag.id))).one() or 0
            existing_milestones = (
                postgres_session.exec(select(func.count(Milestone.id))).one() or 0
            )
            existing_links = (
                postgres_session.exec(select(func.count(IssueTag.issue_id))).one() or 0
            )
            existing_relations = (
                postgres_session.exec(select(func.count(IssueRelation.id))).one() or 0
            )
            if (
                int(existing_issues) > 0
                or int(existing_tags) > 0
                or int(existing_milestones) > 0
                or int(existing_links) > 0
                or int(existing_relations) > 0
            ):
                print(
                    "PostgreSQL destination already contains issue or tag records. "
                    "Refusing to copy. Empty the destination tables first "
                    "if you intend to run this again.",
                    file=sys.stderr,
                )
                sys.exit(1)

            for milestone in source_milestones:
                postgres_session.add(_copy_milestone(milestone))
            for tag in source_tags:
                postgres_session.add(_copy_tag(tag))
            for issue in source_issues:
                postgres_session.add(_copy_issue(issue, parent_issue_id=None))
            postgres_session.flush()
            for issue_id, parent_issue_id in parent_ids.items():
                if parent_issue_id is None:
                    continue
                dest_issue = postgres_session.get(Issue, issue_id)
                if dest_issue is None:
                    print(
                        "Could not apply parent_issue_id; destination issue is missing.",
                        file=sys.stderr,
                    )
                    sys.exit(1)
                dest_issue.parent_issue_id = parent_issue_id
                postgres_session.add(dest_issue)
            for link in source_links:
                postgres_session.add(
                    IssueTag(issue_id=link.issue_id, tag_id=link.tag_id)
                )
            for relation in source_relations:
                postgres_session.add(
                    IssueRelation(
                        id=relation.id,
                        source_issue_id=relation.source_issue_id,
                        target_issue_id=relation.target_issue_id,
                        relation_type=relation.relation_type,
                        created_at=relation.created_at,
                    )
                )
            postgres_session.commit()

            max_issue_id = postgres_session.exec(select(func.max(Issue.id))).one()
            if max_issue_id is not None:
                postgres_session.execute(
                    text(
                        "SELECT setval(pg_get_serial_sequence('issue', 'id'), :max_id)"
                    ),
                    {"max_id": max_issue_id},
                )
            max_tag_id = postgres_session.exec(select(func.max(Tag.id))).one()
            if max_tag_id is not None:
                postgres_session.execute(
                    text(
                        "SELECT setval(pg_get_serial_sequence('tag', 'id'), :max_id)"
                    ),
                    {"max_id": max_tag_id},
                )
            max_milestone_id = postgres_session.exec(select(func.max(Milestone.id))).one()
            if max_milestone_id is not None:
                postgres_session.execute(
                    text(
                        "SELECT setval("
                        "pg_get_serial_sequence('milestone', 'id'), :max_id)"
                    ),
                    {"max_id": max_milestone_id},
                )
            max_relation_id = postgres_session.exec(
                select(func.max(IssueRelation.id))
            ).one()
            if max_relation_id is not None:
                postgres_session.execute(
                    text(
                        "SELECT setval("
                        "pg_get_serial_sequence('issuerelation', 'id'), :max_id)"
                    ),
                    {"max_id": max_relation_id},
                )
            postgres_session.commit()
    except Exception:
        print(
            "Could not copy issues to PostgreSQL. Check DATABASE_URL, "
            "that migrations have been applied, and that the database is reachable.",
            file=sys.stderr,
        )
        sys.exit(1)
    finally:
        sqlite_engine.dispose()
        postgres_engine.dispose()

    print(
        f"Copied {len(source_issues)} issue(s), {len(source_tags)} tag(s), "
        f"{len(source_milestones)} milestone(s), {len(source_links)} issue-tag "
        f"link(s), and {len(source_relations)} relation(s) from SQLite to PostgreSQL."
    )


if __name__ == "__main__":
    migrate()
