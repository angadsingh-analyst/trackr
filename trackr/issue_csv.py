"""CSV serialization for the current Issues filter result."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import csv
import io
from datetime import datetime

from trackr.models import Issue, Tag

CSV_COLUMNS = (
    "ID",
    "Title",
    "Description",
    "Status",
    "Priority",
    "Category",
    "Assignee",
    "Created At",
    "Updated At",
    "Resolved At",
    "Tags",
    "Due Date",
    "Milestone",
)


_FORMULA_PREFIXES = frozenset("=+-@")


def safe_csv_cell(value: object | None) -> str:
    """Neutralize spreadsheet formula interpretation without changing stored data.

    None becomes "". If the first non-whitespace character is =, +, -, or @,
    prefix a leading apostrophe so Excel/Sheets treat the cell as text. The
    original characters stay intact after that apostrophe. csv.writer still
    quotes commas, quotes, and newlines.
    """
    if value is None:
        return ""
    text = str(value)
    stripped = text.lstrip()
    if stripped and stripped[0] in _FORMULA_PREFIXES:
        return "'" + text
    return text


def _csv_timestamp(value: datetime | None) -> str:
    if value is None:
        return ""
    return value.strftime("%Y-%m-%d %H:%M:%S")


def issues_csv(
    issues: list[Issue],
    tags_by_issue_id: Mapping[int, Sequence[Tag]] | None = None,
    milestone_names: Mapping[int, str] | None = None,
) -> str:
    """Return a UTF-8 CSV string for Issue rows. Nulls become empty cells."""
    mapping = tags_by_issue_id or {}
    names = milestone_names or {}
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(CSV_COLUMNS)
    for issue in issues:
        tags = mapping.get(issue.id or 0, ())
        milestone_name = ""
        if issue.milestone_id is not None:
            milestone_name = names.get(issue.milestone_id, "")
        writer.writerow(
            [
                issue.id or "",
                safe_csv_cell(issue.title),
                safe_csv_cell(issue.description),
                safe_csv_cell(issue.status),
                safe_csv_cell(issue.priority),
                safe_csv_cell(issue.category),
                safe_csv_cell(issue.assignee),
                _csv_timestamp(issue.created_at),
                _csv_timestamp(issue.updated_at),
                _csv_timestamp(issue.resolved_at),
                safe_csv_cell("; ".join(tag.name for tag in tags)),
                issue.due_date.isoformat() if issue.due_date else "",
                safe_csv_cell(milestone_name),
            ]
        )
    return buffer.getvalue()
