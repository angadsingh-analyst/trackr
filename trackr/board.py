"""Board column visibility and row partition. No I/O."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from trackr.constants import FILTER_ALL, FILTER_UNRESOLVED, STATUSES

BOARD_COLUMNS = STATUSES


def visible_board_columns(status_filter: str) -> tuple[str, ...]:
    """Return status columns that the current filter can populate."""
    if status_filter == FILTER_ALL:
        return BOARD_COLUMNS
    if status_filter == FILTER_UNRESOLVED:
        return ("Open", "In Progress")
    if status_filter in STATUSES:
        return (status_filter,)
    return BOARD_COLUMNS


def partition_issue_rows(
    rows: Sequence[Mapping[str, object]],
    columns: Sequence[str],
) -> dict[str, list[Mapping[str, object]]]:
    """Group rows by status, preserving incoming order. No extra sorting."""
    groups: dict[str, list[Mapping[str, object]]] = {name: [] for name in columns}
    allowed = set(columns)
    for row in rows:
        status = str(row.get("status") or "")
        if status in allowed:
            groups[status].append(row)
    return groups
