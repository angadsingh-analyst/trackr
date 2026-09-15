"""Dedicated page for a single Milestone."""

import reflex as rx

from trackr import styles
from trackr.components.badge import priority_badge, status_badge
from trackr.components.loading import loading_indicator
from trackr.components.milestone_dialog import (
    create_milestone_dialog,
    edit_milestone_dialog,
)
from trackr.state import AppState
from trackr.template import template


def _breadcrumb() -> rx.Component:
    return rx.hstack(
        rx.link(
            "Milestones",
            href="/milestones",
            size="1",
            underline="none",
            style=styles.LINK,
        ),
        rx.text("/", size="1", style={"color": styles.TEXT_MUTED}),
        rx.text(
            AppState.milestone_detail_name,
            size="1",
            style={"color": styles.TEXT_MUTED},
        ),
        spacing="2",
        align="center",
    )


def _detail_row(label: str, value) -> rx.Component:
    return rx.box(
        rx.text(label, size="1", style={"color": styles.TEXT_MUTED}),
        rx.text(
            value,
            size="2",
            class_name="mt-1",
            style={"color": styles.TEXT_PRIMARY},
        ),
        class_name="min-w-0",
    )


def _assigned_issue_row(row: dict) -> rx.Component:
    return rx.box(
        rx.flex(
            rx.box(
                rx.link(
                    rx.text(
                        "#",
                        row["id"],
                        "  ",
                        row["title"],
                        size="2",
                        weight="medium",
                        class_name="break-words",
                    ),
                    href="/issues/" + row["id"].to_string(),
                    underline="none",
                    style=styles.LINK,
                ),
                rx.cond(
                    row["due_label"] != "",
                    rx.text(
                        row["assignee"],
                        "  ·  ",
                        row["due_label"],
                        size="1",
                        class_name="mt-1",
                        style={"color": styles.TEXT_MUTED},
                    ),
                    rx.text(
                        row["assignee"],
                        size="1",
                        class_name="mt-1",
                        style={"color": styles.TEXT_MUTED},
                    ),
                ),
                class_name="min-w-0",
            ),
            rx.hstack(
                status_badge(row["status"]),
                priority_badge(row["priority"]),
                rx.cond(
                    row["is_archived"],
                    rx.text(
                        "Archived",
                        size="1",
                        weight="medium",
                        style={"color": styles.TEXT_MUTED},
                    ),
                ),
                spacing="2",
                wrap="wrap",
            ),
            justify="between",
            align="start",
            gap="3",
            wrap="wrap",
            width="100%",
        ),
        class_name="border-b py-3 last:border-b-0",
        style={
            "borderColor": styles.BORDER,
            **styles.LIST_ROW_HOVER,
        },
    )


def _issue_group(title: str, rows, empty: str) -> rx.Component:
    return rx.box(
        rx.text(
            title,
            size="1",
            weight="medium",
            style={"color": styles.TEXT_MUTED},
        ),
        rx.cond(
            rows.length() > 0,
            rx.box(rx.foreach(rows, _assigned_issue_row), class_name="mt-2"),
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


def _found_content() -> rx.Component:
    return rx.vstack(
        rx.box(
            _breadcrumb(),
            rx.heading(
                AppState.milestone_detail_name,
                size="6",
                weight="medium",
                class_name="mt-2 break-words",
                style={"color": styles.TEXT_PRIMARY},
            ),
            rx.flex(
                rx.text(
                    rx.cond(
                        AppState.milestone_detail_is_completed,
                        "Completed",
                        "Active",
                    ),
                    size="1",
                    weight="medium",
                    style={"color": styles.TEXT_SECONDARY},
                ),
                rx.cond(
                    AppState.milestone_detail_is_completed,
                    rx.button(
                        "Reopen",
                        variant="outline",
                        size="2",
                        on_click=AppState.reopen_milestone(
                            AppState.milestone_detail_id
                        ),
                        disabled=AppState.is_saving_milestone,
                        style=styles.SECONDARY_BUTTON,
                    ),
                    rx.hstack(
                        rx.button(
                            "Edit",
                            variant="outline",
                            size="2",
                            on_click=AppState.open_edit_milestone(
                                AppState.milestone_detail_id
                            ),
                            style=styles.SECONDARY_BUTTON,
                        ),
                        rx.button(
                            "Complete",
                            variant="outline",
                            size="2",
                            on_click=AppState.complete_milestone(
                                AppState.milestone_detail_id
                            ),
                            disabled=AppState.is_saving_milestone,
                            style=styles.SECONDARY_BUTTON,
                        ),
                        spacing="2",
                    ),
                ),
                justify="between",
                align="center",
                wrap="wrap",
                gap="3",
                width="100%",
                class_name="mt-3",
            ),
            width="100%",
        ),
        rx.box(
            rx.text(
                "Description",
                size="1",
                weight="medium",
                style={"color": styles.TEXT_MUTED},
            ),
            rx.cond(
                AppState.milestone_detail_description != "",
                rx.text(
                    AppState.milestone_detail_description,
                    size="2",
                    class_name="mt-2 leading-relaxed",
                    white_space="pre-wrap",
                    style={"color": styles.TEXT_PRIMARY},
                ),
                rx.text(
                    "No description provided.",
                    size="2",
                    class_name="mt-2",
                    style={"color": styles.TEXT_MUTED},
                ),
            ),
            class_name="border px-6 py-5",
            style=styles.PANEL,
            width="100%",
        ),
        rx.box(
            rx.text(
                "Details",
                size="1",
                weight="medium",
                style={"color": styles.TEXT_MUTED},
            ),
            rx.grid(
                _detail_row("Due date", AppState.milestone_detail_due_label),
                _detail_row("Progress", AppState.milestone_detail_progress),
                rx.cond(
                    AppState.milestone_detail_is_completed,
                    _detail_row(
                        "Completed",
                        AppState.milestone_detail_completed_at,
                    ),
                ),
                columns=rx.breakpoints(initial="1", sm="2", lg="3"),
                spacing="4",
                width="100%",
                class_name="mt-3",
            ),
            class_name="border px-6 py-5",
            style=styles.PANEL,
            width="100%",
        ),
        _issue_group(
            "Active Issues",
            AppState.milestone_detail_active_issues,
            "No active issues assigned.",
        ),
        _issue_group(
            "Archived Issues",
            AppState.milestone_detail_archived_issues,
            "No archived issues assigned.",
        ),
        spacing="6",
        width="100%",
        align="start",
        class_name="min-w-0",
    )


def _missing_content() -> rx.Component:
    return rx.box(
        rx.heading(
            "Milestone not found",
            size="5",
            weight="medium",
            style={"color": styles.TEXT_PRIMARY},
        ),
        rx.text(
            "The milestone may have been removed or the link may be invalid.",
            size="2",
            class_name="mt-3",
            style={"color": styles.TEXT_SECONDARY},
        ),
        rx.link(
            "Back to Milestones",
            href="/milestones",
            class_name="mt-6 inline-block",
            underline="none",
            style=styles.LINK,
        ),
        class_name="rounded-md border p-8",
        style={
            "backgroundColor": styles.BG_SURFACE,
            "borderColor": styles.BORDER,
        },
    )


@rx.page(
    route="/milestones/[milestone_id]",
    title="Milestone",
    on_load=AppState.load_milestone_detail,
)
@template
def milestone_detail() -> rx.Component:
    """Show one milestone loaded from the database by route id."""
    return rx.box(
        create_milestone_dialog(),
        edit_milestone_dialog(),
        rx.cond(
            AppState.milestone_detail_loading,
            loading_indicator(),
            rx.cond(
                AppState.milestone_detail_found,
                _found_content(),
                _missing_content(),
            ),
        ),
    )
