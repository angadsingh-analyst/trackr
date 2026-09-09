"""Issue list backed by the database, with create-issue support."""

import reflex as rx

from trackr import styles
from trackr.components.badge import priority_badge, status_badge
from trackr.components.create_issue_dialog import create_issue_dialog
from trackr.components.delete_issue_dialog import delete_issue_dialog
from trackr.components.edit_issue_dialog import edit_issue_dialog
from trackr.components.issue_filters import issue_filters
from trackr.components.loading import loading_indicator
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
                ),
                href="/issues/" + issue["id"].to_string(),
                underline="none",
                style=styles.LINK,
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
        style=styles.LIST_ROW_HOVER,
    )


def _issues_table() -> rx.Component:
    return rx.box(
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
            style={"minWidth": "760px"},
        ),
        class_name="mt-6 overflow-x-auto rounded-md border",
        style={
            "backgroundColor": styles.BG_SURFACE,
            "borderColor": styles.BORDER,
        },
    )


def _issues_body() -> rx.Component:
    return rx.box(
        issue_filters(),
        rx.cond(
            AppState.issues.length() > 0,
            _issues_table(),
            rx.cond(
                AppState.has_issues,
                rx.box(
                    rx.text(
                        "No issues match your filters.",
                        size="2",
                        style={"color": styles.TEXT_SECONDARY},
                    ),
                    rx.text(
                        "Try adjusting your search or filters.",
                        size="2",
                        class_name="mt-2",
                        style={"color": styles.TEXT_MUTED},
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
                        "No issues yet.",
                        size="2",
                        style={"color": styles.TEXT_SECONDARY},
                    ),
                    rx.text(
                        "Create your first issue to get started.",
                        size="2",
                        class_name="mt-2",
                        style={"color": styles.TEXT_MUTED},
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
                variant="solid",
                size="2",
                on_click=AppState.open_create_issue,
                style=styles.PRIMARY_BUTTON,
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
        rx.cond(
            AppState.issues_loaded,
            _issues_body(),
            loading_indicator(),
        ),
    )
