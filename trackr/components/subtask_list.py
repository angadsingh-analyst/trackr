"""Parent and subtask section on Issue Detail."""

from __future__ import annotations

import reflex as rx

from trackr import styles
from trackr.queries.subtasks import SubtaskRow
from trackr.state import AppState


def subtask_remove_available(*, parent_archived: bool, child_archived: bool) -> bool:
    """Remove from parent is offered only when both parent and child are active."""
    return not parent_archived and not child_archived


def _subtask_row(row: SubtaskRow) -> rx.Component:
    return rx.flex(
        rx.hstack(
            rx.text(
                "#" + row["id"].to_string(),
                size="1",
                style={"color": styles.TEXT_MUTED},
            ),
            rx.link(
                row["title"],
                href="/issues/" + row["id"].to_string(),
                size="2",
                underline="none",
                class_name="break-words",
                style=styles.LINK,
            ),
            rx.text(row["status"], size="1", style={"color": styles.TEXT_SECONDARY}),
            rx.text(row["priority"], size="1", style={"color": styles.TEXT_SECONDARY}),
            rx.text(row["assignee"], size="1", style={"color": styles.TEXT_MUTED}),
            rx.cond(
                row["is_archived"],
                rx.text("Archived", size="1", style={"color": styles.TEXT_MUTED}),
            ),
            spacing="2",
            wrap="wrap",
            align="center",
            class_name="min-w-0",
        ),
        rx.cond(
            AppState.detail_archived,
            rx.fragment(),
            rx.cond(
                row["is_archived"],
                rx.fragment(),
                rx.button(
                    "Remove from parent",
                    type="button",
                    variant="ghost",
                    size="1",
                    on_click=AppState.detach_subtask(row["id"]),
                    disabled=AppState.is_detaching_subtask,
                    custom_attrs={
                        "aria-label": "Remove issue #"
                        + row["id"].to_string()
                        + " from parent"
                    },
                    style=styles.GHOST_BUTTON,
                ),
            ),
        ),
        justify="between",
        align="center",
        wrap="wrap",
        gap="2",
        width="100%",
        class_name="py-2",
        style=styles.LIST_ROW_HOVER,
    )


def _parent_block() -> rx.Component:
    return rx.box(
        rx.text("Parent", size="1", weight="medium", style={"color": styles.TEXT_MUTED}),
        rx.flex(
            rx.hstack(
                rx.link(
                    "#"
                    + AppState.detail_parent_id.to_string()
                    + " — "
                    + AppState.detail_parent_title,
                    href="/issues/" + AppState.detail_parent_id.to_string(),
                    size="2",
                    underline="none",
                    class_name="break-words",
                    style=styles.LINK,
                ),
                rx.cond(
                    AppState.detail_parent_archived,
                    rx.text("Archived", size="1", style={"color": styles.TEXT_MUTED}),
                ),
                spacing="2",
                wrap="wrap",
                align="center",
                class_name="min-w-0",
            ),
            rx.cond(
                AppState.detail_archived,
                rx.box(),
                rx.hstack(
                    rx.button(
                        "Change parent",
                        variant="outline",
                        size="1",
                        on_click=AppState.open_change_parent,
                        style=styles.SECONDARY_BUTTON,
                    ),
                    rx.button(
                        "Remove from parent",
                        variant="ghost",
                        size="1",
                        on_click=AppState.remove_from_parent,
                        disabled=AppState.is_detaching_subtask,
                        style=styles.GHOST_BUTTON,
                    ),
                    spacing="2",
                    wrap="wrap",
                ),
            ),
            justify="between",
            align="center",
            wrap="wrap",
            gap="2",
            width="100%",
            class_name="mt-2",
        ),
        width="100%",
    )


def _parent_subtasks_block() -> rx.Component:
    return rx.box(
        rx.flex(
            rx.vstack(
                rx.text(
                    "Subtasks",
                    size="1",
                    weight="medium",
                    style={"color": styles.TEXT_MUTED},
                ),
                rx.text(
                    AppState.detail_subtask_summary,
                    size="2",
                    class_name="mt-1",
                    style={"color": styles.TEXT_PRIMARY},
                ),
                spacing="0",
                align="start",
            ),
            rx.cond(
                AppState.detail_archived,
                rx.box(),
                rx.hstack(
                    rx.button(
                        "Create subtask",
                        variant="outline",
                        size="1",
                        on_click=AppState.open_create_subtask,
                        style=styles.SECONDARY_BUTTON,
                    ),
                    rx.button(
                        "Add existing issue as subtask",
                        variant="outline",
                        size="1",
                        on_click=AppState.open_link_subtask,
                        style=styles.SECONDARY_BUTTON,
                    ),
                    spacing="2",
                    wrap="wrap",
                ),
            ),
            justify="between",
            align="start",
            wrap="wrap",
            gap="2",
            width="100%",
        ),
        rx.cond(
            AppState.detail_subtasks.length() > 0,
            rx.vstack(
                rx.foreach(AppState.detail_subtasks, _subtask_row),
                spacing="0",
                width="100%",
                class_name="mt-3",
            ),
            rx.text(
                "No subtasks.",
                size="2",
                class_name="mt-3",
                style={"color": styles.TEXT_SECONDARY},
            ),
        ),
        width="100%",
    )


def subtask_section() -> rx.Component:
    """Parent link for children, or subtask list and progress for parents."""
    return rx.box(
        rx.cond(
            AppState.detail_has_parent,
            _parent_block(),
            _parent_subtasks_block(),
        ),
        class_name="border px-6 py-5",
        style=styles.PANEL,
        width="100%",
    )
