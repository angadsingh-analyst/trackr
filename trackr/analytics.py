"""Database-backed analytics helpers for the full Issue table."""

from __future__ import annotations

from calendar import month_abbr
from typing import Any, TypedDict

from sqlmodel import Session, extract, func, select

from trackr.constants import CATEGORIES, PRIORITY_SORT_ORDER
from trackr.models import Issue

UNASSIGNED_LABEL = "Unassigned"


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


def _counts_by(session: Session, column: Any) -> dict[str, int]:
    """Return {label: count} for a grouped Issue column."""
    rows = session.exec(select(column, func.count(Issue.id)).group_by(column)).all()
    counts: dict[str, int] = {}
    for label, count in rows:
        if label is None:
            continue
        counts[str(label)] = int(count)
    return counts


def _fill_labels(order: tuple[str, ...], counts: dict[str, int]) -> list[CountRow]:
    """Keep a stable label order, including zero-count entries."""
    return [{"label": label, "count": counts.get(label, 0)} for label in order]


def status_summary(session: Session) -> tuple[int, int, int, int, float]:
    """Return total, open, in-progress, resolved, and resolution rate."""
    total = int(session.exec(select(func.count(Issue.id))).one() or 0)
    counts = _counts_by(session, Issue.status)
    open_count = counts.get("Open", 0)
    in_progress_count = counts.get("In Progress", 0)
    resolved_count = counts.get("Resolved", 0)
    rate = (resolved_count / total) * 100 if total else 0.0
    return total, open_count, in_progress_count, resolved_count, rate


def average_resolution_hours(session: Session) -> float | None:
    """Average hours from created_at to resolved_at for resolved issues."""
    rows = session.exec(
        select(Issue.created_at, Issue.resolved_at).where(
            Issue.status == "Resolved",
            Issue.created_at.is_not(None),
            Issue.resolved_at.is_not(None),
        )
    ).all()
    durations: list[float] = []
    for created_at, resolved_at in rows:
        if created_at is None or resolved_at is None:
            continue
        durations.append((resolved_at - created_at).total_seconds() / 3600)
    if not durations:
        return None
    return sum(durations) / len(durations)


def priority_breakdown(session: Session) -> list[CountRow]:
    return _fill_labels(PRIORITY_SORT_ORDER, _counts_by(session, Issue.priority))


def category_breakdown(session: Session) -> list[CountRow]:
    return _fill_labels(CATEGORIES, _counts_by(session, Issue.category))


def issues_over_time(session: Session) -> list[TimeRow]:
    """Monthly issue-creation counts, including empty months in the span."""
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

    first_year, first_month = min(counts)
    last_year, last_month = max(counts)
    series: list[TimeRow] = []
    year, month = first_year, first_month
    while (year, month) <= (last_year, last_month):
        series.append(
            {
                "period": f"{month_abbr[month]} {year}",
                "count": counts.get((year, month), 0),
            }
        )
        if month == 12:
            year += 1
            month = 1
        else:
            month += 1
    return series


def assignee_workload(session: Session) -> list[AssigneeRow]:
    """Top five assignees by active (non-Resolved) issue count."""
    rows = session.exec(
        select(Issue.assignee, func.count(Issue.id))
        .where(Issue.status != "Resolved")
        .group_by(Issue.assignee)
        .order_by(func.count(Issue.id).desc())
    ).all()

    merged: dict[str, int] = {}
    for assignee, count in rows:
        name = assignee if assignee else UNASSIGNED_LABEL
        merged[name] = merged.get(name, 0) + int(count)

    ranked = sorted(merged.items(), key=lambda item: item[1], reverse=True)[:5]
    return [{"assignee": name, "count": count} for name, count in ranked]
