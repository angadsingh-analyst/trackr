"""Issue list backed by the database, with create-issue support."""

import reflex as rx

from trackr import styles
from trackr.components.badge import priority_badge, status_badge
from trackr.components.create_issue_dialog import create_issue_dialog
from trackr.components.delete_issue_dialog import delete_issue_dialog
from trackr.components.edit_issue_dialog import edit_issue_dialog
from trackr.components.issue_filters import issue_filters
from trackr.state import AppState, IssueRow
from trackr.template import template


def _issue_table_row(issue: IssueRow) -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.text(issue["id"], size="2", style={"color": styles.TEXT_MUTED})
        ),
        rx.table.cell(
            rx.link(
                rx.text(
                    issue["title"],
                    size="2",
                    weight="medium",
                    style={"color": styles.TEXT_PRIMARY},
                ),
                href="/issues/" + issue["id"].to_string(),
                underline="none",
            )
        ),
        rx.table.cell(status_badge(issue["status"])),
        rx.table.cell(priority_badge(issue["priority"])),
        rx.table.cell(
            rx.text(issue["category"], size="2", style={"color": styles.TEXT_SECONDARY})
        ),
        rx.table.cell(
            rx.text(issue["assignee"], size="2", style={"color": styles.TEXT_SECONDARY})
        ),
        rx.table.cell(
            rx.text(issue["created_at"], size="2", style={"color": styles.TEXT_MUTED})
        ),
        rx.table.cell(
            rx.hstack(
                rx.button(
                    "Edit",
                    size="1",
                    variant="ghost",
                    on_click=AppState.open_edit_issue(issue["id"]),
                    style={"color": styles.TEXT_PRIMARY},
                ),
                rx.button(
                    "Delete",
                    size="1",
                    variant="ghost",
                    on_click=AppState.open_delete_issue(issue["id"], issue["title"]),
                    style={"color": styles.ACCENT_CRITICAL},
                ),
                spacing="2",
            )
        ),
    )


@rx.page(route="/issues", title="Issues", on_load=AppState.load_issues)
@template
def issues() -> rx.Component:
    """Issue list with a create-issue dialog."""
    return rx.box(
        rx.flex(
            rx.box(
                rx.heading(
                    "Issues",
                    size="5",
                    weight="medium",
                    style={"color": styles.TEXT_PRIMARY},
                ),
                rx.text(
                    "All tracked issues.",
                    size="2",
                    class_name="mt-2",
                    style={"color": styles.TEXT_SECONDARY},
                ),
            ),
            rx.button(
                "+ New Issue",
                variant="outline",
                size="2",
                on_click=AppState.open_create_issue,
                style={
                    "color": styles.TEXT_PRIMARY,
                    "borderColor": styles.BORDER,
                    "backgroundColor": styles.BG_SURFACE,
                    "_hover": {
                        "backgroundColor": styles.BG_PAGE,
                        "color": styles.TEXT_PRIMARY,
                    },
                },
            ),
            justify="between",
            align="start",
            width="100%",
            wrap="wrap",
            gap="4",
        ),
        create_issue_dialog(),
        edit_issue_dialog(),
        delete_issue_dialog(),
        issue_filters(),
        rx.cond(
            AppState.issues.length() > 0,
            rx.box(
                rx.table.root(
                    rx.table.header(
                        rx.table.row(
                            rx.table.column_header_cell("ID"),
                            rx.table.column_header_cell("Title"),
                            rx.table.column_header_cell("Status"),
                            rx.table.column_header_cell("Priority"),
                            rx.table.column_header_cell("Category"),
                            rx.table.column_header_cell("Assignee"),
                            rx.table.column_header_cell("Created"),
                            rx.table.column_header_cell("Actions"),
                        )
                    ),
                    rx.table.body(
                        rx.foreach(AppState.issues, _issue_table_row),
                    ),
                    width="100%",
                    variant="ghost",
                    size="2",
                ),
                class_name="mt-6 overflow-x-auto rounded-md border",
                style={
                    "backgroundColor": styles.BG_SURFACE,
                    "borderColor": styles.BORDER,
                },
            ),
            rx.cond(
                AppState.has_issues,
                rx.box(
                    rx.text(
                        "No issues match your current filters.",
                        size="2",
                        style={"color": styles.TEXT_SECONDARY},
                    ),
                    rx.button(
                        "Clear filters",
                        variant="ghost",
                        size="2",
                        on_click=AppState.clear_filters,
                        class_name="mt-3",
                        style={"color": styles.TEXT_PRIMARY},
                    ),
                    class_name="mt-6 rounded-md border p-8",
                    style={
                        "backgroundColor": styles.BG_SURFACE,
                        "borderColor": styles.BORDER,
                    },
                ),
                rx.box(
                    rx.text(
                        "No issues yet. Use + New Issue to add one, or seed the "
                        "database with `uv run python -m trackr.seed`.",
                        size="2",
                        style={"color": styles.TEXT_SECONDARY},
                    ),
                    class_name="mt-6 rounded-md border p-8",
                    style={
                        "backgroundColor": styles.BG_SURFACE,
                        "borderColor": styles.BORDER,
                    },
                ),
            ),
        ),
    )
