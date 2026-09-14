"""Board column visibility and order-preserving partition."""

from trackr.board import partition_issue_rows, visible_board_columns
from trackr.constants import FILTER_ALL, FILTER_UNRESOLVED


def test_visible_columns_all_unresolved_and_specific():
    assert visible_board_columns(FILTER_ALL) == ("Open", "In Progress", "Resolved")
    assert visible_board_columns(FILTER_UNRESOLVED) == ("Open", "In Progress")
    assert visible_board_columns("Open") == ("Open",)
    assert visible_board_columns("In Progress") == ("In Progress",)
    assert visible_board_columns("Resolved") == ("Resolved",)


def test_partition_preserves_order_and_empty_groups():
    rows = [
        {"id": 3, "status": "Resolved", "title": "c"},
        {"id": 1, "status": "Open", "title": "a"},
        {"id": 4, "status": "Open", "title": "d"},
        {"id": 2, "status": "In Progress", "title": "b"},
    ]
    groups = partition_issue_rows(
        rows, visible_board_columns(FILTER_ALL)
    )
    assert [row["id"] for row in groups["Open"]] == [1, 4]
    assert [row["id"] for row in groups["In Progress"]] == [2]
    assert [row["id"] for row in groups["Resolved"]] == [3]


def test_partition_skips_hidden_columns_and_unknown_status():
    rows = [
        {"id": 1, "status": "Open"},
        {"id": 2, "status": "Resolved"},
        {"id": 3, "status": "Mystery"},
    ]
    groups = partition_issue_rows(rows, visible_board_columns(FILTER_UNRESOLVED))
    assert list(groups) == ["Open", "In Progress"]
    assert [row["id"] for row in groups["Open"]] == [1]
    assert groups["In Progress"] == []
    assert "Resolved" not in groups


def test_partition_archived_rows_keep_status_columns():
    rows = [
        {"id": 29, "status": "Resolved", "is_archived": True},
        {"id": 30, "status": "Open", "is_archived": True},
    ]
    groups = partition_issue_rows(rows, visible_board_columns(FILTER_ALL))
    assert [row["id"] for row in groups["Open"]] == [30]
    assert groups["In Progress"] == []
    assert [row["id"] for row in groups["Resolved"]] == [29]
