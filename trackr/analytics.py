"""Database-backed analytics helpers for the full Issue table."""

from __future__ import annotations

import statistics
from calendar import month_abbr
from collections.abc import Callable, Sequence
from datetime import datetime
from typing import Any, NotRequired, TypedDict

from sqlalchemy import distinct
from sqlmodel import Session, case, extract, func, select

from trackr.activity import DashboardActivityRow, to_activity_row
from trackr.constants import (
    ACTIVITY_FIELD_CHANGED,
    CATEGORIES,
    PRIORITY_SORT_ORDER,
)
from trackr.models import Issue, IssueActivity
from trackr.queries.issues import active_issue_clause

UNASSIGNED_LABEL = "Unassigned"

AGING_BUCKETS: tuple[tuple[str, float, float | None], ...] = (
    ("0–1 days", 0.0, 2.0),
    ("2–3 days", 2.0, 4.0),
    ("4–7 days", 4.0, 8.0),
    ("8–14 days", 8.0, 15.0),
    ("15+ days", 15.0, None),
)


class CountRow(TypedDict):
    """A named count used by distribution charts."""

    label: str
    count: int


class TimeRow(TypedDict):
    """A monthly creation count."""

    period: str
    count: int


class AssigneeRow(TypedDict):
    """Active issue count for one assignee."""

    assignee: str
    count: int
    bar_pct: NotRequired[int]


class CreatedResolvedRow(TypedDict):
    """Monthly created and resolved counts."""

    period: str
    created: int
    resolved: int


class OldestRow(TypedDict):
    """One of the oldest currently unresolved issues."""

    id: int
    title: str
    status: str
    priority: str
    age_days: float
    age_bar_pct: int


class ResolutionPriorityRow(TypedDict):
    """Average resolution hours for one priority."""

    label: str
    hours: float | None


class ActiveIssueRow(TypedDict):
    """An issue ranked by field-change activity."""

    id: int
    title: str
    activity_count: int


def _counts_by(session: Session, column: Any, *where_clauses: Any) -> dict[str, int]:
    """Return {label: count} for a grouped Issue column."""
    statement = select(column, func.count(Issue.id)).group_by(column)
    for clause in where_clauses:
        statement = statement.where(clause)
    rows = session.exec(statement).all()
    counts: dict[str, int] = {}
    for label, count in rows:
        if label is None:
            continue
        counts[str(label)] = int(count)
    return counts


def _fill_labels(order: tuple[str, ...], counts: dict[str, int]) -> list[CountRow]:
    """Keep a stable label order, including zero-count entries."""
    return [{"label": label, "count": counts.get(label, 0)} for label in order]


def _duration_hours(created_at: datetime | None, resolved_at: datetime | None) -> float | None:
    if created_at is None or resolved_at is None:
        return None
    return (resolved_at - created_at).total_seconds() / 3600


def _age_days(now: datetime, created_at: datetime | None) -> float:
    if created_at is None:
        return 0.0
    days = (now - created_at).total_seconds() / 86400
    return max(days, 0.0)


def _month_key(value: datetime) -> tuple[int, int]:
    return (value.year, value.month)


def _fill_month_span(
    keys: set[tuple[int, int]],
) -> list[tuple[int, int]]:
    first_year, first_month = min(keys)
    last_year, last_month = max(keys)
    months: list[tuple[int, int]] = []
    year, month = first_year, first_month
    while (year, month) <= (last_year, last_month):
        months.append((year, month))
        if month == 12:
            year += 1
            month = 1
        else:
            month += 1
    return months


def status_summary(session: Session) -> tuple[int, int, int, int, float]:
    """Return active-workspace total, open, in-progress, resolved, and rate."""
    active = active_issue_clause()
    total = int(
        session.exec(select(func.count(Issue.id)).where(active)).one() or 0
    )
    counts = _counts_by(session, Issue.status, active)
    open_count = counts.get("Open", 0)
    in_progress_count = counts.get("In Progress", 0)
    resolved_count = counts.get("Resolved", 0)
    rate = (resolved_count / total) * 100 if total else 0.0
    return total, open_count, in_progress_count, resolved_count, rate


def resolved_issue_rows(session: Session) -> list[tuple]:
    """Priority and timestamps for resolved issues with both timestamps.

    Historical: includes archived issues so archiving completed work does not
    rewrite resolution averages.
    """
    return list(
        session.exec(
            select(Issue.priority, Issue.created_at, Issue.resolved_at).where(
                Issue.status == "Resolved",
                Issue.created_at.is_not(None),
                Issue.resolved_at.is_not(None),
            )
        ).all()
    )


def unresolved_issue_rows(session: Session) -> list[tuple]:
    """Fields needed for aging and oldest-unresolved lists (active only)."""
    return list(
        session.exec(
            select(
                Issue.id,
                Issue.title,
                Issue.status,
                Issue.priority,
                Issue.created_at,
            ).where(Issue.status != "Resolved", active_issue_clause())
        ).all()
    )


def resolution_from_rows(
    rows: list[tuple],
) -> tuple[float | None, float | None, list[ResolutionPriorityRow]]:
    """Average, median, and per-priority averages from resolved timestamp rows."""
    durations: list[float] = []
    by_priority: dict[str, list[float]] = {name: [] for name in PRIORITY_SORT_ORDER}
    for priority, created_at, resolved_at in rows:
        hours = _duration_hours(created_at, resolved_at)
        if hours is None:
            continue
        durations.append(hours)
        if priority in by_priority:
            by_priority[priority].append(hours)

    average = round(sum(durations) / len(durations), 1) if durations else None
    median = round(statistics.median(durations), 1) if durations else None
    by_priority_rows = [
        {
            "label": name,
            "hours": (round(sum(values) / len(values), 1) if values else None),
        }
        for name, values in by_priority.items()
    ]
    return average, median, by_priority_rows


def average_resolution_hours(session: Session) -> float | None:
    """Average hours from created_at to resolved_at for resolved issues."""
    average, _, _ = resolution_from_rows(resolved_issue_rows(session))
    return average


def critical_unresolved(session: Session) -> tuple[int, float]:
    """Unresolved Critical count and share of all active Critical issues."""
    active = active_issue_clause()
    total_critical = int(
        session.exec(
            select(func.count(Issue.id)).where(Issue.priority == "Critical", active)
        ).one()
        or 0
    )
    unresolved = int(
        session.exec(
            select(func.count(Issue.id)).where(
                Issue.priority == "Critical",
                Issue.status != "Resolved",
                active,
            )
        ).one()
        or 0
    )
    rate = (unresolved / total_critical) * 100 if total_critical else 0.0
    return unresolved, rate


def aging_and_oldest(
    rows: list[tuple],
    now: datetime,
) -> tuple[list[CountRow], list[OldestRow]]:
    """Build aging buckets and the five oldest unresolved issues."""
    buckets = [0] * len(AGING_BUCKETS)
    oldest_source: list[OldestRow] = []
    for issue_id, title, status, priority, created_at in rows:
        age = _age_days(now, created_at)
        for index, (_label, low, high) in enumerate(AGING_BUCKETS):
            if high is None:
                if age >= low:
                    buckets[index] += 1
                    break
            elif low <= age < high:
                buckets[index] += 1
                break
        oldest_source.append({
            "id": int(issue_id or 0),
            "title": title,
            "status": status,
            "priority": priority,
            "age_days": round(age, 1),
            "age_bar_pct": 0,
        })

    aging = [
        {"label": label, "count": buckets[index]}
        for index, (label, _low, _high) in enumerate(AGING_BUCKETS)
    ]
    oldest = sorted(
        oldest_source,
        key=lambda row: (-row["age_days"], row["id"]),
    )[:5]
    return aging, oldest


def created_vs_resolved(session: Session) -> list[CreatedResolvedRow]:
    """Monthly created vs resolved counts for every Issue row.

    Historical performance chart: includes archived issues. Archiving old
    completed work must not rewrite this trend.
    """
    rows = list(session.exec(select(Issue.created_at, Issue.resolved_at)).all())
    created_counts: dict[tuple[int, int], int] = {}
    resolved_counts: dict[tuple[int, int], int] = {}
    for created_at, resolved_at in rows:
        if created_at is not None:
            key = _month_key(created_at)
            created_counts[key] = created_counts.get(key, 0) + 1
        if resolved_at is not None:
            key = _month_key(resolved_at)
            resolved_counts[key] = resolved_counts.get(key, 0) + 1

    keys = set(created_counts) | set(resolved_counts)
    if not keys:
        return []

    series: list[CreatedResolvedRow] = []
    for year, month in _fill_month_span(keys):
        series.append({
            "period": f"{month_abbr[month]} {year}",
            "created": created_counts.get((year, month), 0),
            "resolved": resolved_counts.get((year, month), 0),
        })
    return series


def priority_breakdown(session: Session) -> list[CountRow]:
    return _fill_labels(
        PRIORITY_SORT_ORDER, _counts_by(session, Issue.priority, active_issue_clause())
    )


def unresolved_priority_counts(session: Session) -> list[CountRow]:
    """Unresolved issue counts for every priority, including zeros."""
    rows = session.exec(
        select(Issue.priority, func.count(Issue.id))
        .where(Issue.status != "Resolved", active_issue_clause())
        .group_by(Issue.priority)
    ).all()
    counts = {
        str(label): int(count) for label, count in rows if label is not None
    }
    return _fill_labels(PRIORITY_SORT_ORDER, counts)


def category_breakdown(session: Session) -> list[CountRow]:
    return _fill_labels(
        CATEGORIES, _counts_by(session, Issue.category, active_issue_clause())
    )


def issues_over_time(session: Session) -> list[TimeRow]:
    """Monthly issue-creation counts, including empty months in the span.

    Historical: includes archived issues so creation history is preserved.
    """
    year_col = extract("year", Issue.created_at)
    month_col = extract("month", Issue.created_at)
    rows = session.exec(
        select(year_col, month_col, func.count(Issue.id))
        .group_by(year_col, month_col)
        .order_by(year_col, month_col)
    ).all()

    counts: dict[tuple[int, int], int] = {}
    for year, month, count in rows:
        if year is None or month is None:
            continue
        counts[(int(year), int(month))] = int(count)
    if not counts:
        return []

    series: list[TimeRow] = []
    for year, month in _fill_month_span(set(counts)):
        series.append(
            {
                "period": f"{month_abbr[month]} {year}",
                "count": counts.get((year, month), 0),
            }
        )
    return series


def assignee_workload(session: Session) -> list[AssigneeRow]:
    """Top five assignees by active (non-Resolved, not archived) issue count."""
    rows = session.exec(
        select(Issue.assignee, func.count(Issue.id))
        .where(Issue.status != "Resolved", active_issue_clause())
        .group_by(Issue.assignee)
        .order_by(func.count(Issue.id).desc())
    ).all()

    merged: dict[str, int] = {}
    for assignee, count in rows:
        name = assignee if assignee else UNASSIGNED_LABEL
        merged[name] = merged.get(name, 0) + int(count)

    ranked = sorted(merged.items(), key=lambda item: item[1], reverse=True)[:5]
    return [{"assignee": name, "count": count} for name, count in ranked]


def reopened_issue_count(session: Session) -> int:
    """Distinct currently-active issues reopened from Resolved.

    Operational health: archived reopened issues are excluded. Historical
    status-change rows remain in the database.
    """
    count = session.exec(
        select(func.count(distinct(IssueActivity.issue_id)))
        .join(Issue, Issue.id == IssueActivity.issue_id)
        .where(
            IssueActivity.field_name == "status",
            IssueActivity.old_value == "Resolved",
            IssueActivity.new_value.in_(("Open", "In Progress")),
            active_issue_clause(),
        )
    ).one()
    return int(count or 0)


def status_change_count(session: Session) -> int:
    """Total persisted Status field-change events.

    Historical: includes activity on archived issues.
    """
    count = session.exec(
        select(func.count(IssueActivity.id)).where(
            IssueActivity.event_type == ACTIVITY_FIELD_CHANGED,
            IssueActivity.field_name == "status",
        )
    ).one()
    return int(count or 0)


def most_active_issues(session: Session) -> list[ActiveIssueRow]:
    """Top five active issues by field-change activity, excluding Created events."""
    activity_count = func.count(IssueActivity.id)
    rows = session.exec(
        select(Issue.id, Issue.title, activity_count)
        .join(IssueActivity, IssueActivity.issue_id == Issue.id)
        .where(
            IssueActivity.event_type == ACTIVITY_FIELD_CHANGED,
            active_issue_clause(),
        )
        .group_by(Issue.id, Issue.title)
        .order_by(activity_count.desc(), Issue.id.asc())
        .limit(5)
    ).all()
    return [
        {
            "id": int(issue_id or 0),
            "title": title,
            "activity_count": int(count),
        }
        for issue_id, title, count in rows
    ]


def pulse_text(
    total_issues: int,
    unresolved_count: int,
    critical_unresolved_count: int,
    oldest_unresolved_age: float | None,
    reopened_count: int,
) -> str:
    """Format Trackr Pulse from values already loaded for the dashboard."""
    if total_issues <= 0:
        return "No issues yet."
    if unresolved_count <= 0:
        return "No unresolved issues · workspace is clear"
    if critical_unresolved_count > 0:
        critical_part = f"{critical_unresolved_count} critical"
    else:
        critical_part = "no Critical issues"
    parts = [f"{unresolved_count} unresolved", critical_part]
    if oldest_unresolved_age is not None:
        parts.append(f"oldest unresolved {oldest_unresolved_age}d")
    if reopened_count > 0:
        parts.append(f"{reopened_count} reopened")
    return " · ".join(parts)


def oldest_unresolved_age_days(session: Session, now: datetime) -> float | None:
    """Age in days of the oldest unresolved active issue, or None if none exist."""
    created_at = session.exec(
        select(func.min(Issue.created_at)).where(
            Issue.status != "Resolved",
            active_issue_clause(),
        )
    ).one()
    if created_at is None:
        return None
    return round(_age_days(now, created_at), 1)


def issue_insight_text(
    issue: Issue,
    records: Sequence[IssueActivity],
    now: datetime,
) -> str:
    """One operational line from an Issue and its already-loaded activity."""
    change_count = sum(
        1 for row in records if row.event_type == ACTIVITY_FIELD_CHANGED
    )
    reopen_count = sum(
        1
        for row in records
        if row.event_type == ACTIVITY_FIELD_CHANGED
        and row.field_name == "status"
        and row.old_value == "Resolved"
        and row.new_value in ("Open", "In Progress")
    )
    change_part = "1 change" if change_count == 1 else f"{change_count} changes"
    if issue.status == "Resolved":
        hours = _duration_hours(issue.created_at, issue.resolved_at)
        if hours is None:
            lead = "Resolved"
        elif hours < 48:
            lead = f"Resolved in {hours:.1f} hours"
        else:
            lead = f"Resolved in {hours / 24:.1f} days"
    else:
        age = round(_age_days(now, issue.created_at), 1)
        lead = f"{issue.status} for {age} days"
    parts = [lead, change_part]
    if reopen_count > 0:
        parts.append(f"Reopened {reopen_count}×")
    return " · ".join(parts)


def _with_age_bar_pct(
    rows: list[OldestRow],
    max_age: float | None = None,
) -> list[OldestRow]:
    """Set age_bar_pct relative to max_age, or the oldest row if omitted."""
    scale = (
        max_age
        if max_age is not None
        else max((row["age_days"] for row in rows), default=0.0)
    )
    scaled: list[OldestRow] = []
    for row in rows:
        if scale > 0:
            pct = round((row["age_days"] / scale) * 100)
        else:
            pct = 0
        scaled.append({**row, "age_bar_pct": pct})
    return scaled


NEEDS_ATTENTION_LIMIT = 5
RECENT_ACTIVITY_LIMIT = 6


def needs_attention(
    session: Session,
    now: datetime,
    limit: int = NEEDS_ATTENTION_LIMIT,
    global_oldest_age: float | None = None,
) -> list[OldestRow]:
    """Unresolved issues ranked Critical→Low, then oldest first."""
    priority_rank = case(
        *[
            (Issue.priority == name, index)
            for index, name in enumerate(PRIORITY_SORT_ORDER)
        ],
        else_=len(PRIORITY_SORT_ORDER),
    )
    rows = session.exec(
        select(
            Issue.id,
            Issue.title,
            Issue.status,
            Issue.priority,
            Issue.created_at,
        )
        .where(Issue.status != "Resolved", active_issue_clause())
        .order_by(priority_rank, Issue.created_at.asc())
        .limit(limit)
    ).all()
    built: list[OldestRow] = [
        {
            "id": int(issue_id or 0),
            "title": title,
            "status": status,
            "priority": priority,
            "age_days": round(_age_days(now, created_at), 1),
            "age_bar_pct": 0,
        }
        for issue_id, title, status, priority, created_at in rows
    ]
    return _with_age_bar_pct(built, max_age=global_oldest_age)


def recent_activity_feed(
    session: Session,
    format_datetime: Callable[[datetime | None], str],
    limit: int = RECENT_ACTIVITY_LIMIT,
) -> list[DashboardActivityRow]:
    """Latest activity rows joined to Issue, newest first."""
    rows = session.exec(
        select(IssueActivity, Issue)
        .join(Issue, IssueActivity.issue_id == Issue.id)
        .order_by(IssueActivity.created_at.desc(), IssueActivity.id.desc())
        .limit(limit)
    ).all()
    feed: list[DashboardActivityRow] = []
    for activity, issue in rows:
        mapped = to_activity_row(activity, format_datetime)
        feed.append(
            {
                **mapped,
                "issue_id": int(issue.id or 0),
                "issue_title": issue.title,
            }
        )
    return feed
