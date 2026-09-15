"""Dialog and form for creating a new issue."""

import reflex as rx

from trackr import styles
from trackr.constants import (
    CATEGORIES,
    DEFAULT_CATEGORY,
    DEFAULT_PRIORITY,
    DEFAULT_STATUS,
    PRIORITIES,
    STATUSES,
    TITLE_MAX_LENGTH,
)
from trackr.components.tag_selector import create_tag_selector
from trackr.state import AppState


def _label(text: str) -> rx.Component:
    return rx.text(
        text,
        size="2",
        weight="medium",
        style={"color": styles.TEXT_PRIMARY},
    )


def _select(name: str, items: tuple[str, ...], default: str) -> rx.Component:
    return rx.select(
        list(items),
        name=name,
        default_value=default,
        position="popper",
        size="2",
        width="100%",
    )


def create_issue_dialog() -> rx.Component:
    """Controlled dialog containing the create-issue form."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(
                rx.cond(AppState.creating_subtask, "New Subtask", "New Issue")
            ),
            rx.dialog.description(
                rx.cond(
                    AppState.creating_subtask,
                    "Add a subtask of the current issue. Required fields are marked.",
                    "Add a tracked issue. Required fields are marked.",
                )
            ),
            rx.form(
                rx.vstack(
                    rx.cond(
                        AppState.form_error != "",
                        rx.text(
                            AppState.form_error,
                            size="2",
                            style={"color": styles.ACCENT_CRITICAL},
                        ),
                    ),
                    rx.vstack(
                        _label("Title *"),
                        rx.input(
                            name="title",
                            placeholder="Authentication timeout on Safari",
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
                            name="description",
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
                            _select("status", STATUSES, DEFAULT_STATUS),
                            spacing="1",
                            width="100%",
                            align="stretch",
                        ),
                        rx.vstack(
                            _label("Priority"),
                            _select("priority", PRIORITIES, DEFAULT_PRIORITY),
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
                        _select("category", CATEGORIES, DEFAULT_CATEGORY),
                        spacing="1",
                        width="100%",
                        align="stretch",
                    ),
                    rx.vstack(
                        _label("Assignee"),
                        rx.input(
                            name="assignee",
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
                                value=AppState.create_due_date,
                                on_change=AppState.set_create_due_date,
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
                                AppState.create_milestone_labels,
                                value=AppState.create_milestone_label,
                                on_change=AppState.set_create_milestone_label,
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
                    create_tag_selector(),
                    rx.hstack(
                        rx.spacer(),
                        rx.button(
                            "Cancel",
                            type="button",
                            variant="outline",
                            size="2",
                            color_scheme="gray",
                            on_click=AppState.close_create_issue,
                            disabled=AppState.is_creating_issue,
                            style=styles.SECONDARY_BUTTON,
                        ),
                        rx.button(
                            rx.cond(
                                AppState.is_creating_issue,
                                "Creating...",
                                rx.cond(
                                    AppState.creating_subtask,
                                    "Create Subtask",
                                    "Create Issue",
                                ),
                            ),
                            type="submit",
                            variant="solid",
                            size="2",
                            disabled=AppState.is_creating_issue,
                            style={**styles.PRIMARY_BUTTON, **styles.MUTATION_BUTTON},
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
                on_submit=AppState.create_issue,
                reset_on_submit=True,
                width="100%",
                key=AppState.create_form_key.to_string(),
            ),
            style=styles.DIALOG_SURFACE,
        ),
        open=AppState.show_create_issue,
        on_open_change=AppState.set_create_issue_open,
    )
