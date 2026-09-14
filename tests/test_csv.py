"""CSV serialization and formula neutralization."""

from datetime import datetime

from trackr.constants import DEFAULT_SORT, FILTER_ALL
from trackr.issue_csv import CSV_COLUMNS, issues_csv, safe_csv_cell
from trackr.models import Issue
from trackr.queries.issues import filtered_issue_statement


def test_safe_csv_formula_prefixes():
    for raw in ("=1+1", "+cmd", "-2", "@SUM(A1)", " =1+1", "\t+hack"):
        out = safe_csv_cell(raw)
        assert out.startswith("'")
        assert raw.lstrip()[0] in "=+-@" or raw[0] in " \t"


def test_safe_csv_none_and_plain_text():
    assert safe_csv_cell(None) == ""
    assert safe_csv_cell("Normal title") == "Normal title"


def test_issues_csv_special_cells():
    issue = Issue(
        id=7,
        title='Say "hello", please',
        description="line1\nline2",
        status="Open",
        priority="Low",
        category="General",
        assignee=None,
        created_at=datetime(2026, 9, 14, 12, 0, 0),
        updated_at=datetime(2026, 9, 14, 12, 0, 0),
    )
    issue2 = Issue(
        id=8,
        title="Unicode café",
        description="=HYPERLINK",
        status="Open",
        priority="Low",
        category="General",
        assignee=None,
        created_at=datetime(2026, 9, 14, 12, 0, 0),
        updated_at=datetime(2026, 9, 14, 12, 0, 0),
    )
    text = issues_csv([issue, issue2])
    header = text.splitlines()[0]
    assert header == ",".join(CSV_COLUMNS)
    assert CSV_COLUMNS[-1] == "Tags"
    assert "match_excerpt" not in text
    assert "Say" in text
    assert "hello" in text
    assert "café" in text
    assert "'=HYPERLINK" in text
    assert "None" not in text.splitlines()[1]


def test_csv_population_matches_filter(seeded_session):
    rows = list(
        seeded_session.exec(
            filtered_issue_statement(
                "search",
                FILTER_ALL,
                FILTER_ALL,
                FILTER_ALL,
                FILTER_ALL,
                None,
                DEFAULT_SORT,
            )
        ).all()
    )
    text = issues_csv(rows)
    exported_ids = [int(line.split(",")[0]) for line in text.splitlines()[1:]]
    assert exported_ids == [row.id for row in rows]
    assert "Matched in description" not in text
