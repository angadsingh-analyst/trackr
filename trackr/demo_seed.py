"""Replace Trackr issue data with the portfolio demo dataset.

Destructive. Requires --apply. Never prints DATABASE_URL.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from sqlalchemy import text, update
from sqlmodel import Session, create_engine, delete

from trackr.constants import (
    ACTIVITY_ARCHIVED,
    ACTIVITY_CREATED,
    ACTIVITY_DUE_DATE_CHANGED,
    ACTIVITY_DUE_DATE_REMOVED,
    ACTIVITY_DUE_DATE_SET,
    ACTIVITY_FIELD_CHANGED,
    ACTIVITY_MILESTONE_ASSIGNED,
    ACTIVITY_MILESTONE_CHANGED,
    ACTIVITY_MILESTONE_REMOVED,
    ACTIVITY_PARENT_REMOVED,
    ACTIVITY_PARENT_SET,
    ACTIVITY_RELATION_ADDED,
    ACTIVITY_RELATION_REMOVED,
    ACTIVITY_SUBTASK_ADDED,
    ACTIVITY_SUBTASK_REMOVED,
    ACTIVITY_TAG_ADDED,
    ACTIVITY_TAG_REMOVED,
)
from trackr.demo_data import (
    DEMO_DATA_VERSION,
    DEMO_ISSUE_PARENTS,
    DEMO_ISSUE_RELATIONS,
    DEMO_ISSUE_TAGS,
    DEMO_MILESTONES,
    DEMO_TAGS,
    IssueSpec,
    anchor_datetime,
    materialize,
    parse_anchor_date,
    validate_dataset,
    was_reopened,
)
from trackr.models import Issue, IssueActivity, IssueRelation, IssueTag, Milestone, Tag

ROOT = Path(__file__).resolve().parents[1]
SQLITE_URL = "sqlite:///trackr.db"


def _normalize_url(url: str) -> str:
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url.removeprefix("postgres://")
    return url


def _load_postgres_url() -> str:
    env_path = ROOT / ".env"
    for line in env_path.read_text().splitlines():
        if line.startswith("DATABASE_URL="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("No DATABASE_URL in .env; cannot target PostgreSQL.")


def _engine(target: str):
    if target == "sqlite":
        return create_engine(SQLITE_URL), "SQLite"
    url = _normalize_url(_load_postgres_url())
    if "sqlite" in url.lower():
        raise SystemExit("PostgreSQL target expected a Postgres URL.")
    return create_engine(url), "PostgreSQL"


def _age_days(now, created_at) -> float:
    return max((now - created_at).total_seconds() / 86400, 0.0)


def _format_counts(counter: Counter, order: tuple[str, ...]) -> str:
    parts = [f"{label} {counter.get(label, 0)}" for label in order]
    extras = [f"{label} {count}" for label, count in sorted(counter.items()) if label not in order]
    return ", ".join(parts + extras)


def summarize_dataset(issues: list[IssueSpec], anchor: date) -> dict:
    activity = len(issues) + sum(len(spec["events"]) for spec in issues)
    unresolved = [
        spec
        for spec in issues
        if spec["status"] != "Resolved" and spec["archived_at"] is None
    ]
    now = anchor_datetime(anchor)
    oldest = None
    if unresolved:
        oldest_created = min(spec["created_at"] for spec in unresolved)
        oldest = round(_age_days(now, oldest_created), 1)
    return {
        "version": DEMO_DATA_VERSION,
        "anchor": anchor.isoformat(),
        "issues": len(issues),
        "tags": len(DEMO_TAGS),
        "issue_tags": len(DEMO_ISSUE_TAGS),
        "relations": len(DEMO_ISSUE_RELATIONS),
        "subtasks": len(DEMO_ISSUE_PARENTS),
        "milestones": len(DEMO_MILESTONES),
        "activity": activity,
        "status": Counter(spec["status"] for spec in issues),
        "priority": Counter(spec["priority"] for spec in issues),
        "category": Counter(spec["category"] for spec in issues),
        "reopened": sum(1 for spec in issues if was_reopened(spec["events"])),
        "oldest_unresolved": oldest,
    }


def print_dry_run(summary: dict) -> None:
    oldest = summary["oldest_unresolved"]
    oldest_label = "—" if oldest is None else f"{oldest}d"
    print(f"Trackr demo dataset v{summary['version']}")
    print(f"Anchor: {summary['anchor']}")
    print(f"Issues: {summary['issues']}")
    print(f"Tags: {summary['tags']}")
    print(f"Issue tags: {summary['issue_tags']}")
    print(f"Relations: {summary['relations']}")
    print(f"Subtasks: {summary['subtasks']}")
    print(f"Milestones: {summary['milestones']}")
    print(f"Activity events: {summary['activity']}")
    print(
        "Statuses: "
        + _format_counts(
            summary["status"],
            ("Open", "In Progress", "Resolved"),
        )
    )
    print(
        "Priorities: "
        + _format_counts(summary["priority"], ("Critical", "High", "Medium", "Low"))
    )
    print(
        "Categories: "
        + _format_counts(
            summary["category"],
            (
                "Frontend",
                "Backend",
                "Data",
                "Authentication",
                "Performance",
                "General",
            ),
        )
    )
    print(f"Reopened: {summary['reopened']}")
    print(f"Oldest unresolved: {oldest_label}")


def seed_into_session(
    session: Session, issues: list[IssueSpec], anchor: date
) -> tuple[int, int]:
    """Insert a materialized dataset. Caller owns the transaction."""
    tag_created = min(spec["created_at"] for spec in issues)
    for tag_id, name in DEMO_TAGS:
        session.add(
            Tag(
                id=tag_id,
                name=name,
                normalized_name=name.casefold(),
                created_at=tag_created,
            )
        )
    session.flush()
    for (
        milestone_id,
        name,
        description,
        due_offset,
        completed_offset,
    ) in DEMO_MILESTONES:
        due_date = (
            anchor + timedelta(days=due_offset) if due_offset is not None else None
        )
        completed_at = None
        if completed_offset is not None:
            completed_at = anchor_datetime(anchor + timedelta(days=completed_offset))
        session.add(
            Milestone(
                id=milestone_id,
                name=name,
                description=description,
                due_date=due_date,
                completed_at=completed_at,
                created_at=tag_created,
                updated_at=completed_at or tag_created,
            )
        )
    session.flush()
    activity_count = 0
    for spec in issues:
        issue = Issue(
            id=spec["id"],
            title=spec["title"],
            description=spec["description"],
            status=spec["status"],
            priority=spec["priority"],
            category=spec["category"],
            assignee=spec["assignee"],
            created_at=spec["created_at"],
            updated_at=spec["updated_at"],
            resolved_at=spec["resolved_at"],
            archived_at=spec["archived_at"],
            due_date=spec["due_date"],
            milestone_id=spec["milestone_id"],
        )
        session.add(issue)
        session.flush()
        if issue.id != spec["id"]:
            raise ValueError(f"unstable issue id for {spec['title']}")
        session.add(
            IssueActivity(
                issue_id=spec["id"],
                event_type=ACTIVITY_CREATED,
                created_at=spec["created_at"],
            )
        )
        activity_count += 1
        for event in spec["events"]:
            event_type = event.get("event_type") or ACTIVITY_FIELD_CHANGED
            if event_type == ACTIVITY_ARCHIVED:
                session.add(
                    IssueActivity(
                        issue_id=spec["id"],
                        event_type=ACTIVITY_ARCHIVED,
                        created_at=event["at"],
                    )
                )
            elif event_type == ACTIVITY_TAG_ADDED:
                session.add(
                    IssueActivity(
                        issue_id=spec["id"],
                        event_type=ACTIVITY_TAG_ADDED,
                        new_value=event["new"],
                        created_at=event["at"],
                    )
                )
            elif event_type == ACTIVITY_TAG_REMOVED:
                session.add(
                    IssueActivity(
                        issue_id=spec["id"],
                        event_type=ACTIVITY_TAG_REMOVED,
                        old_value=event["old"],
                        created_at=event["at"],
                    )
                )
            elif event_type in {
                ACTIVITY_DUE_DATE_SET,
                ACTIVITY_DUE_DATE_CHANGED,
                ACTIVITY_DUE_DATE_REMOVED,
                ACTIVITY_MILESTONE_ASSIGNED,
                ACTIVITY_MILESTONE_CHANGED,
                ACTIVITY_MILESTONE_REMOVED,
            }:
                session.add(
                    IssueActivity(
                        issue_id=spec["id"],
                        event_type=event_type,
                        old_value=event["old"],
                        new_value=event["new"],
                        created_at=event["at"],
                    )
                )
            elif event_type in {
                ACTIVITY_RELATION_ADDED,
                ACTIVITY_RELATION_REMOVED,
                ACTIVITY_SUBTASK_ADDED,
                ACTIVITY_SUBTASK_REMOVED,
                ACTIVITY_PARENT_SET,
                ACTIVITY_PARENT_REMOVED,
            }:
                session.add(
                    IssueActivity(
                        issue_id=spec["id"],
                        event_type=event_type,
                        field_name=event["field"] or None,
                        old_value=event["old"],
                        new_value=event["new"],
                        created_at=event["at"],
                    )
                )
            else:
                session.add(
                    IssueActivity(
                        issue_id=spec["id"],
                        event_type=ACTIVITY_FIELD_CHANGED,
                        field_name=event["field"],
                        old_value=event["old"],
                        new_value=event["new"],
                        created_at=event["at"],
                    )
                )
            activity_count += 1
    for issue_id, tag_id in DEMO_ISSUE_TAGS:
        session.add(IssueTag(issue_id=issue_id, tag_id=tag_id))
    for child_id, parent_id in DEMO_ISSUE_PARENTS:
        child = session.get(Issue, child_id)
        if child is None:
            raise ValueError(f"missing child issue {child_id}")
        child.parent_issue_id = parent_id
        session.add(child)
    for rel_id, source_id, target_id, relation_type in DEMO_ISSUE_RELATIONS:
        session.add(
            IssueRelation(
                id=rel_id,
                source_issue_id=source_id,
                target_issue_id=target_id,
                relation_type=relation_type,
                created_at=min(
                    next(spec["created_at"] for spec in issues if spec["id"] == source_id),
                    next(spec["created_at"] for spec in issues if spec["id"] == target_id),
                ),
            )
        )
    session.flush()
    return len(issues), activity_count


def _reset_sequences_before(session: Session, dialect: str) -> None:
    if dialect == "sqlite":
        sequence = session.execute(
            text(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name='sqlite_sequence'"
            )
        ).first()
        if sequence is not None:
            session.execute(
                text(
                    "DELETE FROM sqlite_sequence WHERE name IN "
                    "('issue', 'issueactivity', 'tag', 'issuerelation', 'milestone')"
                )
            )
    elif dialect == "postgresql":
        session.execute(text("ALTER SEQUENCE IF EXISTS issue_id_seq RESTART WITH 1"))
        session.execute(
            text("ALTER SEQUENCE IF EXISTS issueactivity_id_seq RESTART WITH 1")
        )
        session.execute(text("ALTER SEQUENCE IF EXISTS tag_id_seq RESTART WITH 1"))
        session.execute(
            text("ALTER SEQUENCE IF EXISTS issuerelation_id_seq RESTART WITH 1")
        )
        session.execute(text("ALTER SEQUENCE IF EXISTS milestone_id_seq RESTART WITH 1"))


def _reset_sequences_after(session: Session, dialect: str) -> None:
    if dialect == "sqlite":
        sequence = session.execute(
            text(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name='sqlite_sequence'"
            )
        ).first()
        if sequence is not None:
            session.execute(
                text(
                    "DELETE FROM sqlite_sequence WHERE name IN "
                    "('issue', 'issueactivity', 'tag', 'issuerelation', 'milestone')"
                )
            )
            session.execute(
                text(
                    "INSERT INTO sqlite_sequence(name, seq) "
                    "SELECT 'issue', COALESCE(MAX(id), 0) FROM issue"
                )
            )
            session.execute(
                text(
                    "INSERT INTO sqlite_sequence(name, seq) "
                    "SELECT 'issueactivity', COALESCE(MAX(id), 0) FROM issueactivity"
                )
            )
            session.execute(
                text(
                    "INSERT INTO sqlite_sequence(name, seq) "
                    "SELECT 'tag', COALESCE(MAX(id), 0) FROM tag"
                )
            )
            session.execute(
                text(
                    "INSERT INTO sqlite_sequence(name, seq) "
                    "SELECT 'issuerelation', COALESCE(MAX(id), 0) FROM issuerelation"
                )
            )
            session.execute(
                text(
                    "INSERT INTO sqlite_sequence(name, seq) "
                    "SELECT 'milestone', COALESCE(MAX(id), 0) FROM milestone"
                )
            )
    elif dialect == "postgresql":
        session.execute(
            text(
                "SELECT setval("
                "pg_get_serial_sequence('issue', 'id'), "
                "COALESCE((SELECT MAX(id) FROM issue), 1))"
            )
        )
        session.execute(
            text(
                "SELECT setval("
                "pg_get_serial_sequence('issueactivity', 'id'), "
                "COALESCE((SELECT MAX(id) FROM issueactivity), 1))"
            )
        )
        session.execute(
            text(
                "SELECT setval("
                "pg_get_serial_sequence('tag', 'id'), "
                "COALESCE((SELECT MAX(id) FROM tag), 1))"
            )
        )
        session.execute(
            text(
                "SELECT setval("
                "pg_get_serial_sequence('issuerelation', 'id'), "
                "COALESCE((SELECT MAX(id) FROM issuerelation), 1))"
            )
        )
        session.execute(
            text(
                "SELECT setval("
                "pg_get_serial_sequence('milestone', 'id'), "
                "COALESCE((SELECT MAX(id) FROM milestone), 1))"
            )
        )


def reset_and_seed(
    session: Session, dialect: str, issues: list[IssueSpec], anchor: date
) -> tuple[int, int]:
    try:
        session.exec(delete(IssueRelation))
        session.exec(update(Issue).values(parent_issue_id=None, milestone_id=None))
        session.exec(delete(IssueTag))
        session.exec(delete(IssueActivity))
        session.exec(delete(Issue))
        session.exec(delete(Milestone))
        session.exec(delete(Tag))
        _reset_sequences_before(session, dialect)
        session.flush()
        counts = seed_into_session(session, issues, anchor)
        _reset_sequences_after(session, dialect)
        session.commit()
        return counts
    except Exception:
        session.rollback()
        raise


def apply_target(target: str, issues: list[IssueSpec], anchor: date) -> tuple[int, int]:
    engine, label = _engine(target)
    print(f"Applying demo dataset to {label}.")
    try:
        with Session(engine) as session:
            counts = reset_and_seed(
                session,
                "sqlite" if label == "SQLite" else "postgresql",
                issues,
                anchor,
            )
        return counts
    finally:
        engine.dispose()


def load_dataset(anchor: date) -> list[IssueSpec]:
    issues = materialize(anchor)
    validate_dataset(issues, anchor=anchor)
    return issues


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Replace issue data with the Trackr portfolio demo dataset. "
            "Timestamps are offsets from an anchor date at 12:00 UTC."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Anchor behaviour:\n"
            "  Omit --anchor-date, or pass today, to use the current UTC date.\n"
            "  Pass YYYY-MM-DD for a reproducible dataset (same logical issues,\n"
            "  same relative ages, timestamps shifted to that date).\n"
            "  The clock is always 12:00 UTC so issue ages stay stable during a seed.\n"
            "\n"
            "Examples:\n"
            "  uv run python -m trackr.demo_seed\n"
            "  uv run python -m trackr.demo_seed --apply --target sqlite\n"
            "  uv run python -m trackr.demo_seed --apply --target postgres "
            "--anchor-date today\n"
            "  uv run python -m trackr.demo_seed --apply --target both "
            "--anchor-date 2026-09-14\n"
        ),
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Required to write. Deletes existing issues and activity, then inserts.",
    )
    parser.add_argument(
        "--target",
        choices=("sqlite", "postgres", "both"),
        default="sqlite",
        help="Destination database. The dialect label is printed; the URL is never printed.",
    )
    parser.add_argument(
        "--anchor-date",
        default=None,
        metavar="DATE",
        help=(
            "Origin calendar date (YYYY-MM-DD or today). "
            "Default: current UTC date. Materialized times use 12:00 UTC that day."
        ),
    )
    args = parser.parse_args()
    try:
        anchor = parse_anchor_date(args.anchor_date)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc

    try:
        issues = load_dataset(anchor)
    except ValueError as exc:
        raise SystemExit(f"Dataset validation failed: {exc}") from exc

    print_dry_run(summarize_dataset(issues, anchor))
    if not args.apply:
        print("No database write. Re-run with --apply to replace existing data.")
        return

    targets = ("sqlite", "postgres") if args.target == "both" else (args.target,)
    for target in targets:
        issue_count, activity = apply_target(target, issues, anchor)
        print(f"Seeded {issue_count} issues and {activity} activity rows.")


if __name__ == "__main__":
    main()
