"""Milestone list with Active and Completed sections."""

import reflex as rx

from trackr import styles
from trackr.components.loading import loading_indicator
from trackr.components.milestone_dialog import (
    create_milestone_dialog,
    edit_milestone_dialog,
)
from trackr.state import AppState
from trackr.template import template


def _milestone_card(row: dict) -> rx.Component:
    return rx.box(
        rx.flex(
            rx.box(
                rx.link(
                    rx.text(
                        row["name"],
                        size="2",
                        weight="medium",
                        class_name="break-words",
                    ),
                    href="/milestones/" + row["id"].to_string(),
                    underline="none",
                    style=styles.LINK,
                ),
                rx.cond(
                    row["description_excerpt"] != "",
                    rx.text(
                        row["description_excerpt"],
                        size="1",
                        class_name="mt-1 break-words",
                        style={"color": styles.TEXT_MUTED},
                    ),
                ),
                rx.text(
                    row["due_label"],
                    "  ·  ",
                    row["state_label"],
                    size="1",
                    class_name="mt-1",
                    style={"color": styles.TEXT_SECONDARY},
                ),
                rx.text(
                    row["progress"],
                    "  ·  ",
                    row["active_issue_count"],
                    " active issues",
                    size="1",
                    class_name="mt-1",
                    style={"color": styles.TEXT_MUTED},
                ),
                class_name="min-w-0",
            ),
            rx.cond(
                row["is_completed"],
                rx.button(
                    "Reopen",
                    size="1",
                    variant="outline",
                    on_click=AppState.reopen_milestone(row["id"]),
                    disabled=AppState.is_saving_milestone,
                    style=styles.TABLE_EDIT_BUTTON,
                ),
                rx.hstack(
                    rx.button(
                        "Edit",
                        size="1",
                        variant="outline",
                        on_click=AppState.open_edit_milestone(row["id"]),
                        style=styles.TABLE_EDIT_BUTTON,
                    ),
                    rx.button(
                        "Complete",
                        size="1",
                        variant="outline",
                        on_click=AppState.complete_milestone(row["id"]),
                        disabled=AppState.is_saving_milestone,
                        style=styles.TABLE_EDIT_BUTTON,
                    ),
                    spacing="2",
                ),
            ),
            justify="between",
            align="start",
            gap="3",
            wrap="wrap",
            width="100%",
        ),
        class_name="border-b py-4 last:border-b-0",
        style={
            "borderColor": styles.BORDER,
            **styles.LIST_ROW_HOVER,
        },
    )


def _section(title: str, rows, empty: str) -> rx.Component:
    return rx.box(
        rx.text(
            title,
            size="1",
            weight="medium",
            style={"color": styles.TEXT_MUTED},
        ),
        rx.cond(
            rows.length() > 0,
            rx.box(rx.foreach(rows, _milestone_card), class_name="mt-2"),
            rx.text(
                empty,
                size="2",
                class_name="mt-2",
                style={"color": styles.TEXT_SECONDARY},
            ),
        ),
        class_name="border px-6 py-5",
        style=styles.PANEL,
        width="100%",
    )


@rx.page(route="/milestones", title="Milestones", on_load=AppState.load_milestones)
@template
def milestones() -> rx.Component:
    """Active and completed planning milestones."""
    return rx.box(
        rx.flex(
            rx.box(
                rx.heading(
                    "Milestones",
                    size="6",
                    weight="medium",
                    style={"color": styles.TEXT_PRIMARY},
                ),
                rx.text(
                    "Group work around dated planning targets.",
                    size="2",
                    class_name="mt-2",
                    style={"color": styles.TEXT_SECONDARY},
                ),
            ),
            rx.button(
                "+ New Milestone",
                variant="solid",
                size="2",
                on_click=AppState.open_create_milestone,
                style=styles.PRIMARY_BUTTON,
            ),
            justify="between",
            align="start",
            width="100%",
            wrap="wrap",
            gap="4",
        ),
        create_milestone_dialog(),
        edit_milestone_dialog(),
        rx.cond(
            AppState.milestones_loaded,
            rx.vstack(
                _section(
                    "Active",
                    AppState.active_milestone_rows,
                    "No active milestones.",
                ),
                _section(
                    "Completed",
                    AppState.completed_milestone_rows,
                    "No completed milestones.",
                ),
                spacing="6",
                width="100%",
                class_name="mt-6",
            ),
            rx.box(loading_indicator(), class_name="mt-6"),
        ),
    )
