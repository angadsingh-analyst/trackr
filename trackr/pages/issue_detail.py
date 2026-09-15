"""Dedicated page for a single issue."""

import reflex as rx

from trackr import styles
from trackr.components.add_relation_dialog import add_relation_dialog
from trackr.components.archive_issue_dialog import archive_issue_dialog
from trackr.components.activity_list import activity_list
from trackr.components.badge import category_badge, priority_badge, status_badge
from trackr.components.change_parent_dialog import change_parent_dialog
from trackr.components.create_issue_dialog import create_issue_dialog
from trackr.components.delete_issue_dialog import delete_issue_dialog
from trackr.components.edit_issue_dialog import edit_issue_dialog
from trackr.components.link_subtask_dialog import link_subtask_dialog
from trackr.components.loading import loading_indicator
from trackr.components.related_issues import related_issues_section
from trackr.components.subtask_list import subtask_section
from trackr.components.tag_chip import detail_tag_chips
from trackr.constants import STATUSES
from trackr.state import AppState
from trackr.template import template


def _breadcrumb() -> rx.Component:
    return rx.hstack(
        rx.link(
            "Issues",
            href=AppState.detail_issues_href,
            size="1",
            underline="none",
            style=styles.LINK,
        ),
        rx.text("/", size="1", style={"color": styles.TEXT_MUTED}),
        rx.text(
            "#" + AppState.detail_issue_id.to_string(),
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


def _found_content() -> rx.Component:
    return rx.vstack(
        rx.box(
            _breadcrumb(),
            rx.heading(
                AppState.detail_title,
                size="6",
                weight="medium",
                class_name="mt-2 break-words",
                style={"color": styles.TEXT_PRIMARY},
            ),
            rx.flex(
                rx.hstack(
                    priority_badge(AppState.detail_priority),
                    status_badge(AppState.detail_status),
                    category_badge(AppState.detail_category),
                    rx.cond(
                        AppState.detail_archived,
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
                rx.cond(
                    AppState.detail_archived,
                    rx.hstack(
                        rx.button(
                            "Restore",
                            variant="outline",
                            size="2",
                            on_click=AppState.restore_issue(AppState.detail_issue_id),
                            disabled=AppState.is_restoring_issue,
                            style=styles.SECONDARY_BUTTON,
                        ),
                        rx.button(
                            "Permanently Delete",
                            variant="outline",
                            size="2",
                            on_click=AppState.open_delete_issue(
                                AppState.detail_issue_id,
                                AppState.detail_title,
                            ),
                            style=styles.DESTRUCTIVE_OUTLINE_BUTTON,
                        ),
                        spacing="2",
                        align="center",
                        wrap="wrap",
                    ),
                    rx.hstack(
                        rx.cond(
                            AppState.is_updating_status,
                            rx.spinner(size="1"),
                        ),
                        rx.text(
                            "Status",
                            size="1",
                            style={"color": styles.TEXT_MUTED},
                        ),
                        rx.select(
                            list(STATUSES),
                            value=AppState.detail_status,
                            on_change=AppState.update_issue_status,
                            disabled=AppState.is_updating_status,
                            position="popper",
                            size="2",
                            variant="classic",
                            custom_attrs={"aria-label": "Status"},
                            style={**styles.FILTER_CONTROL, "minWidth": "10rem"},
                        ),
                        rx.button(
                            "Edit Issue",
                            variant="outline",
                            size="2",
                            on_click=AppState.open_edit_issue(AppState.detail_issue_id),
                            style=styles.SECONDARY_BUTTON,
                        ),
                        rx.button(
                            "Archive",
                            variant="outline",
                            size="2",
                            on_click=AppState.open_archive_issue(
                                AppState.detail_issue_id,
                                AppState.detail_title,
                            ),
                            style=styles.SECONDARY_BUTTON,
                        ),
                        spacing="2",
                        align="center",
                        wrap="wrap",
                    ),
                ),
                justify="between",
                align="center",
                wrap="wrap",
                gap="3",
                width="100%",
                class_name="mt-3",
            ),
            rx.text(
                AppState.detail_insight,
                size="2",
                class_name="mt-2 break-words",
                style={"color": styles.TEXT_SECONDARY},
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
                AppState.detail_description != "",
                rx.text(
                    AppState.detail_description,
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
                _detail_row("Issue ID", "#" + AppState.detail_issue_id.to_string()),
                _detail_row("Assignee", AppState.detail_assignee),
                rx.box(
                    rx.text("Tags", size="1", style={"color": styles.TEXT_MUTED}),
                    rx.box(detail_tag_chips(), class_name="mt-1"),
                    class_name="min-w-0",
                ),
                rx.cond(
                    AppState.detail_due_label != "",
                    _detail_row("Due date", AppState.detail_due_label),
                    _detail_row("Due date", "None"),
                ),
                rx.cond(
                    AppState.detail_milestone_id > 0,
                    rx.box(
                        rx.text(
                            "Milestone",
                            size="1",
                            style={"color": styles.TEXT_MUTED},
                        ),
                        rx.link(
                            AppState.detail_milestone_name,
                            href="/milestones/"
                            + AppState.detail_milestone_id.to_string(),
                            size="2",
                            class_name="mt-1",
                            underline="none",
                            style=styles.LINK,
                        ),
                        class_name="min-w-0",
                    ),
                    _detail_row("Milestone", "None"),
                ),
                _detail_row("Created", AppState.detail_created_at),
                _detail_row("Last Updated", AppState.detail_updated_at),
                _detail_row("Resolved", AppState.detail_resolved_at),
                rx.cond(
                    AppState.detail_archived,
                    _detail_row(
                        "Archived on",
                        AppState.detail_archived_at,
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
        subtask_section(),
        related_issues_section(),
        activity_list(),
        spacing="6",
        width="100%",
        align="start",
        class_name="min-w-0",
    )


def _missing_content() -> rx.Component:
    return rx.box(
        rx.heading(
            "Issue not found",
            size="5",
            weight="medium",
            style={"color": styles.TEXT_PRIMARY},
        ),
        rx.text(
            "The issue may have been deleted or the link may be invalid.",
            size="2",
            class_name="mt-3",
            style={"color": styles.TEXT_SECONDARY},
        ),
        rx.link(
            "Back to Issues",
            href="/issues",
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


@rx.page(route="/issues/[issue_id]", title="Issue", on_load=AppState.load_issue_detail)
@template
def issue_detail() -> rx.Component:
    """Show one issue loaded from the database by route id."""
    return rx.box(
        edit_issue_dialog(),
        archive_issue_dialog(),
        delete_issue_dialog(),
        create_issue_dialog(),
        add_relation_dialog(),
        link_subtask_dialog(),
        change_parent_dialog(),
        rx.cond(
            AppState.detail_loading,
            loading_indicator(),
            rx.cond(
                AppState.detail_issue_found,
                _found_content(),
                _missing_content(),
            ),
        ),
    )
