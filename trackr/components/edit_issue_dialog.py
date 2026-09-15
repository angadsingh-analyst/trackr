"""Dialog for editing an existing issue."""

import reflex as rx

from trackr import styles
from trackr.constants import (
    CATEGORIES,
    PRIORITIES,
    STATUSES,
    TITLE_MAX_LENGTH,
)
from trackr.components.tag_selector import edit_tag_selector
from trackr.state import AppState


def _label(text: str) -> rx.Component:
    return rx.text(
        text,
        size="2",
        weight="medium",
        style={"color": styles.TEXT_PRIMARY},
    )


def _select(value, on_change, items: tuple[str, ...]) -> rx.Component:
    return rx.select(
        list(items),
        value=value,
        on_change=on_change,
        position="popper",
        size="2",
        width="100%",
    )


def edit_issue_dialog() -> rx.Component:
    """Controlled dialog for updating an existing issue."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title("Edit Issue"),
            rx.dialog.description("Update the selected issue."),
            rx.vstack(
                rx.cond(
                    AppState.edit_form_error != "",
                    rx.text(
                        AppState.edit_form_error,
                        size="2",
                        style={"color": styles.ACCENT_CRITICAL},
                    ),
                ),
                rx.vstack(
                    _label("Title *"),
                    rx.input(
                        value=AppState.edit_title,
                        on_change=AppState.set_edit_title,
                        placeholder="Issue title",
                        max_length=TITLE_MAX_LENGTH,
                        width="100%",
                    ),
                    spacing="1",
                    width="100%",
                    align="stretch",
                ),
                rx.vstack(
                    _label("Description"),
                    rx.text_area(
                        value=AppState.edit_description,
                        on_change=AppState.set_edit_description,
                        placeholder="Optional details",
                        resize="vertical",
                        min_height="96px",
                        width="100%",
                    ),
                    spacing="1",
                    width="100%",
                    align="stretch",
                ),
                rx.grid(
                    rx.vstack(
                        _label("Status"),
                        _select(
                            AppState.edit_status,
                            AppState.set_edit_status,
                            STATUSES,
                        ),
                        spacing="1",
                        width="100%",
                        align="stretch",
                    ),
                    rx.vstack(
                        _label("Priority"),
                        _select(
                            AppState.edit_priority,
                            AppState.set_edit_priority,
                            PRIORITIES,
                        ),
                        spacing="1",
                        width="100%",
                        align="stretch",
                    ),
                    columns=rx.breakpoints(initial="1", sm="2"),
                    spacing="3",
                    width="100%",
                ),
                rx.vstack(
                    _label("Category"),
                    _select(
                        AppState.edit_category,
                        AppState.set_edit_category,
                        CATEGORIES,
                    ),
                    spacing="1",
                    width="100%",
                    align="stretch",
                ),
                rx.vstack(
                    _label("Assignee"),
                    rx.input(
                        value=AppState.edit_assignee,
                        on_change=AppState.set_edit_assignee,
                        placeholder="Optional",
                        width="100%",
                    ),
                    spacing="1",
                    width="100%",
                    align="stretch",
                ),
                rx.grid(
                    rx.vstack(
                        _label("Due date"),
                        rx.input(
                            type="date",
                            value=AppState.edit_due_date,
                            on_change=AppState.set_edit_due_date,
                            width="100%",
                            custom_attrs={"aria-label": "Due date"},
                        ),
                        spacing="1",
                        width="100%",
                        align="stretch",
                    ),
                    rx.vstack(
                        _label("Milestone"),
                        rx.select(
                            AppState.edit_milestone_labels,
                            value=AppState.edit_milestone_label,
                            on_change=AppState.set_edit_milestone_label,
                            position="popper",
                            size="2",
                            width="100%",
                            custom_attrs={"aria-label": "Milestone"},
                        ),
                        spacing="1",
                        width="100%",
                        align="stretch",
                    ),
                    columns=rx.breakpoints(initial="1", sm="2"),
                    spacing="3",
                    width="100%",
                ),
                edit_tag_selector(),
                    rx.hstack(
                    rx.spacer(),
                    rx.button(
                        "Cancel",
                        type="button",
                        variant="outline",
                        size="2",
                        color_scheme="gray",
                        on_click=AppState.close_edit_issue,
                        disabled=AppState.is_saving_issue,
                        style=styles.SECONDARY_BUTTON,
                    ),
                    rx.button(
                        rx.cond(
                            AppState.is_saving_issue,
                            "Saving...",
                            "Save Changes",
                        ),
                        type="button",
                        variant="solid",
                        size="2",
                        disabled=AppState.is_saving_issue,
                        style={**styles.PRIMARY_BUTTON, **styles.MUTATION_BUTTON},
                        on_click=AppState.save_issue,
                    ),
                    spacing="3",
                    width="100%",
                    justify="end",
                    wrap="wrap",
                ),
                spacing="4",
                width="100%",
                align="stretch",
            ),
            style=styles.DIALOG_SURFACE,
        ),
        open=AppState.show_edit_issue,
        on_open_change=AppState.set_edit_issue_open,
    )
