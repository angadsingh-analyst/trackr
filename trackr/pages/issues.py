"""Issue list backed by the database, with create-issue support."""

import reflex as rx

from trackr import styles
from trackr.components.badge import priority_badge, status_badge
from trackr.components.archive_issue_dialog import archive_issue_dialog
from trackr.components.create_issue_dialog import create_issue_dialog
from trackr.components.delete_issue_dialog import delete_issue_dialog
from trackr.components.edit_issue_dialog import edit_issue_dialog
from trackr.components.issue_board import issue_board
from trackr.components.issue_filters import issue_filters
from trackr.components.loading import loading_indicator
from trackr.components.tag_chip import compact_tag_chips
from trackr.issues_filters import VIEW_BOARD, VIEW_TABLE
from trackr.state import AppState, IssueRow
from trackr.template import template


def _issue_table_row(issue: IssueRow) -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.text(issue["id"], size="1", style={"color": styles.TEXT_MUTED})
        ),
        rx.table.cell(
            rx.vstack(
                rx.link(
                    rx.cond(
                        issue["title_hit"] != "",
                        rx.text(
                            issue["title_prefix"],
                            rx.text(
                                issue["title_hit"],
                                as_="span",
                                style={
                                    "backgroundColor": styles.ACCENT_TINT,
                                    "borderRadius": "2px",
                                    "fontWeight": "500",
                                },
                            ),
                            issue["title_suffix"],
                            size="2",
                            weight="medium",
                            class_name="break-words",
                        ),
                        rx.text(
                            issue["title"],
                            size="2",
                            weight="medium",
                            class_name="break-words",
                        ),
                    ),
                    href="/issues/" + issue["id"].to_string(),
                    underline="none",
                    class_name="min-w-0",
                    style=styles.LINK,
                ),
                rx.cond(
                    issue["match_excerpt"] != "",
                    rx.text(
                        "Matched in description: “",
                        issue["excerpt_prefix"],
                        rx.text(
                            issue["excerpt_hit"],
                            as_="span",
                            style={
                                "backgroundColor": styles.ACCENT_TINT,
                                "borderRadius": "2px",
                                "fontWeight": "500",
                            },
                        ),
                        issue["excerpt_suffix"],
                        "”",
                        size="1",
                        class_name="break-words",
                        style={"color": styles.TEXT_MUTED},
                    ),
                ),
                compact_tag_chips(issue),
                rx.cond(
                    issue["due_label"] != "",
                    rx.text(
                        issue["due_label"],
                        size="1",
                        style={"color": styles.TEXT_MUTED},
                    ),
                ),
                rx.cond(
                    issue["milestone_name"] != "",
                    rx.text(
                        issue["milestone_name"],
                        size="1",
                        style={"color": styles.TEXT_MUTED},
                    ),
                ),
                spacing="1",
                align="start",
                class_name="min-w-0",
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
            rx.text(issue["created_at"], size="1", style={"color": styles.TEXT_MUTED})
        ),
        rx.table.cell(
            rx.cond(
                issue["is_archived"],
                rx.hstack(
                    rx.button(
                        "Restore",
                        size="1",
                        variant="outline",
                        on_click=AppState.restore_issue(issue["id"]),
                        disabled=AppState.is_restoring_issue,
                        style=styles.TABLE_EDIT_BUTTON,
                    ),
                    rx.button(
                        "Permanently Delete",
                        size="1",
                        variant="outline",
                        on_click=AppState.open_delete_issue(issue["id"], issue["title"]),
                        style=styles.TABLE_DELETE_BUTTON,
                    ),
                    spacing="2",
                ),
                rx.hstack(
                    rx.button(
                        "Edit",
                        size="1",
                        variant="outline",
                        on_click=AppState.open_edit_issue(issue["id"]),
                        style=styles.TABLE_EDIT_BUTTON,
                    ),
                    rx.button(
                        "Archive",
                        size="1",
                        variant="outline",
                        on_click=AppState.open_archive_issue(
                            issue["id"], issue["title"]
                        ),
                        style=styles.TABLE_EDIT_BUTTON,
                    ),
                    spacing="2",
                ),
            )
        ),
        style=styles.LIST_ROW_HOVER,
    )


def _view_chip(label: str) -> rx.Component:
    is_active = AppState.view == label
    return rx.button(
        label,
        size="1",
        variant="outline",
        on_click=AppState.set_issues_view(label),
        custom_attrs={
            "aria-pressed": rx.cond(is_active, "true", "false"),
            "aria-label": f"{label} view",
        },
        style={
            **styles.BUTTON_BASE,
            "paddingInline": "0.75rem",
            "paddingBlock": "0.25rem",
            "fontWeight": rx.cond(is_active, "medium", "regular"),
            "backgroundColor": rx.cond(is_active, styles.ACCENT_TINT, "transparent"),
            "color": rx.cond(is_active, styles.ACCENT, styles.TEXT_SECONDARY),
            "borderColor": rx.cond(is_active, styles.ACCENT, "transparent"),
            "_hover": {
                "backgroundColor": rx.cond(
                    is_active, styles.ACCENT_TINT, styles.BG_SECONDARY
                ),
                "color": rx.cond(is_active, styles.ACCENT, styles.TEXT_PRIMARY),
                "borderColor": rx.cond(is_active, styles.ACCENT, "transparent"),
            },
        },
    )


def _view_toggle() -> rx.Component:
    return rx.flex(
        _view_chip(VIEW_TABLE),
        _view_chip(VIEW_BOARD),
        custom_attrs={"role": "group", "aria-label": "Issues view"},
        align="center",
        gap="1",
    )


def _issues_table() -> rx.Component:
    return rx.box(
        rx.table.root(
            rx.table.header(
                rx.table.row(
                    rx.table.column_header_cell("ID", style=styles.TABLE_HEADER),
                    rx.table.column_header_cell("Title", style=styles.TABLE_HEADER),
                    rx.table.column_header_cell("Status", style=styles.TABLE_HEADER),
                    rx.table.column_header_cell(
                        "Priority", style=styles.TABLE_HEADER
                    ),
                    rx.table.column_header_cell(
                        "Category", style=styles.TABLE_HEADER
                    ),
                    rx.table.column_header_cell(
                        "Assignee", style=styles.TABLE_HEADER
                    ),
                    rx.table.column_header_cell("Created", style=styles.TABLE_HEADER),
                    rx.table.column_header_cell("Actions", style=styles.TABLE_HEADER),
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
        class_name="mt-4 overflow-x-auto border",
        style=styles.PANEL,
    )


def _issues_body() -> rx.Component:
    return rx.box(
        issue_filters(),
        rx.cond(
            AppState.issues.length() > 0,
            rx.cond(AppState.view == VIEW_BOARD, issue_board(), _issues_table()),
            rx.cond(
                AppState.has_issues,
                rx.box(
                    rx.text(
                        rx.cond(
                            AppState.is_archived_scope,
                            "No archived issues match your filters.",
                            "No issues match your filters.",
                        ),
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
                        style=styles.GHOST_BUTTON,
                    ),
                    class_name="mt-4 border px-6 py-5",
                    style=styles.PANEL,
                ),
                rx.box(
                    rx.text(
                        rx.cond(
                            AppState.is_archived_scope,
                            "No archived issues",
                            "No issues yet.",
                        ),
                        size="2",
                        style={"color": styles.TEXT_SECONDARY},
                    ),
                    rx.text(
                        rx.cond(
                            AppState.is_archived_scope,
                            "Archived issues will appear here and can be restored later.",
                            "Create your first issue to get started.",
                        ),
                        size="2",
                        class_name="mt-2",
                        style={"color": styles.TEXT_MUTED},
                    ),
                    class_name="mt-4 border px-6 py-5",
                    style=styles.PANEL,
                ),
            ),
        ),
    )


@rx.page(route="/issues", title="Issues", on_load=AppState.sync_issues_from_url)
@template
def issues() -> rx.Component:
    """Issue list with a create-issue dialog."""
    return rx.box(
        rx.flex(
            rx.box(
                rx.heading(
                    "Issues",
                    size="6",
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
            rx.flex(
                _view_toggle(),
                rx.button(
                    "Export CSV",
                    variant="outline",
                    size="2",
                    on_click=AppState.export_issues_csv,
                    disabled=AppState.issues.length() == 0,
                    style=styles.SECONDARY_BUTTON,
                ),
                rx.button(
                    "+ New Issue",
                    variant="solid",
                    size="2",
                    on_click=AppState.open_create_issue,
                    style=styles.PRIMARY_BUTTON,
                ),
                gap="3",
                wrap="wrap",
                align="center",
            ),
            justify="between",
            align="start",
            width="100%",
            wrap="wrap",
            gap="4",
        ),
        create_issue_dialog(),
        edit_issue_dialog(),
        archive_issue_dialog(),
        delete_issue_dialog(),
        rx.cond(
            AppState.issues_loaded,
            _issues_body(),
            loading_indicator(),
        ),
    )
