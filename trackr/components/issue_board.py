"""Kanban Board for the current filtered Issues population."""

import reflex as rx

from trackr import styles
from trackr.components.badge import priority_badge
from trackr.components.tag_chip import compact_tag_chips
from trackr.constants import STATUSES
from trackr.state import AppState, IssueRow

_EMPTY_COPY = {
    "Open": ("No open issues", "No open issues match your filters."),
    "In Progress": ("No issues in progress", "No issues in progress match your filters."),
    "Resolved": ("No resolved issues", "No resolved issues match your filters."),
}


def _title_block(issue: IssueRow) -> rx.Component:
    return rx.vstack(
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
        spacing="1",
        align="start",
        class_name="min-w-0",
        width="100%",
    )


def _move_menu(issue: IssueRow) -> rx.Component:
    return rx.dropdown_menu.root(
        rx.dropdown_menu.trigger(
            rx.button(
                "Move",
                size="1",
                variant="outline",
                disabled=AppState.is_updating_status,
                custom_attrs={
                    "aria-label": "Move issue " + issue["id"].to_string(),
                },
                style=styles.TABLE_EDIT_BUTTON,
            ),
        ),
        rx.dropdown_menu.content(
            *[
                rx.cond(
                    issue["status"] != status,
                    rx.dropdown_menu.item(
                        f"Move to {status}",
                        on_click=AppState.move_issue_status(issue["id"], status),
                    ),
                )
                for status in STATUSES
            ],
        ),
    )


def _board_card(issue: IssueRow) -> rx.Component:
    return rx.box(
        rx.flex(
            rx.text(
                "#" + issue["id"].to_string(),
                size="1",
                style={"color": styles.TEXT_MUTED},
            ),
            rx.cond(
                issue["is_archived"],
                rx.button(
                    "Restore",
                    size="1",
                    variant="outline",
                    on_click=AppState.restore_issue(issue["id"]),
                    disabled=AppState.is_restoring_issue,
                    custom_attrs={
                        "aria-label": "Restore issue " + issue["id"].to_string(),
                    },
                    style=styles.TABLE_EDIT_BUTTON,
                ),
                rx.hstack(
                    _move_menu(issue),
                    rx.button(
                        "Archive",
                        size="1",
                        variant="outline",
                        on_click=AppState.open_archive_issue(
                            issue["id"], issue["title"]
                        ),
                        custom_attrs={
                            "aria-label": "Archive issue " + issue["id"].to_string(),
                        },
                        style=styles.TABLE_EDIT_BUTTON,
                    ),
                    spacing="2",
                    align="center",
                ),
            ),
            justify="between",
            align="center",
            width="100%",
            gap="2",
        ),
        rx.cond(
            issue["is_archived"],
            rx.text(
                "Archived",
                size="1",
                weight="medium",
                style={"color": styles.TEXT_MUTED},
            ),
        ),
        _title_block(issue),
        rx.cond(
            issue["due_label"] != "",
            rx.text(
                issue["due_label"],
                size="1",
                style={"color": styles.TEXT_MUTED},
            ),
        ),
        compact_tag_chips(issue),
        rx.flex(
            priority_badge(issue["priority"]),
            rx.text(
                issue["category"],
                size="1",
                style={"color": styles.TEXT_SECONDARY},
            ),
            rx.text(
                issue["assignee"],
                size="1",
                style={"color": styles.TEXT_SECONDARY},
            ),
            wrap="wrap",
            align="center",
            gap="2",
            width="100%",
            class_name="mt-2",
        ),
        rx.text(
            issue["created_at"],
            size="1",
            class_name="mt-2",
            style={"color": styles.TEXT_MUTED},
        ),
        class_name="border px-3 py-3",
        style=styles.BOARD_CARD,
        width="100%",
    )


def _column_empty(status: str) -> rx.Component:
    idle, filtered = _EMPTY_COPY[status]
    return rx.cond(
        AppState.filters_active,
        rx.text(filtered, size="2", style={"color": styles.TEXT_MUTED}),
        rx.text(idle, size="2", style={"color": styles.TEXT_MUTED}),
    )


def _board_column(status: str, rows) -> rx.Component:
    return rx.box(
        rx.text(
            f"{status} · ",
            rows.length(),
            size="2",
            weight="medium",
            style={"color": styles.TEXT_PRIMARY},
        ),
        rx.box(
            rx.cond(
                rows.length() > 0,
                rx.vstack(
                    rx.foreach(rows, _board_card),
                    spacing="3",
                    width="100%",
                    class_name="mt-3",
                ),
                rx.box(_column_empty(status), class_name="mt-3"),
            ),
            style=styles.BOARD_CARD_STACK,
        ),
        style=styles.BOARD_COLUMN,
        class_name="min-w-0",
    )


def issue_board() -> rx.Component:
    """Partitioned Board for AppState.issues."""
    return rx.flex(
        rx.cond(
            AppState.show_board_open,
            _board_column("Open", AppState.board_open_issues),
        ),
        rx.cond(
            AppState.show_board_in_progress,
            _board_column("In Progress", AppState.board_in_progress_issues),
        ),
        rx.cond(
            AppState.show_board_resolved,
            _board_column("Resolved", AppState.board_resolved_issues),
        ),
        align="start",
        gap="4",
        width="100%",
        class_name="mt-4",
        style=styles.BOARD_SCROLL,
    )
