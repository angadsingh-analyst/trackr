"""Dialogs for creating and editing a Milestone."""

import reflex as rx

from trackr import styles
from trackr.constants import MILESTONE_DESCRIPTION_MAX_LENGTH, MILESTONE_NAME_MAX_LENGTH
from trackr.state import AppState


def _label(text: str) -> rx.Component:
    return rx.text(
        text,
        size="2",
        weight="medium",
        style={"color": styles.TEXT_PRIMARY},
    )


def _milestone_form(title: str, description: str, on_close) -> rx.Component:
    return rx.dialog.content(
        rx.dialog.title(title),
        rx.dialog.description(description),
        rx.vstack(
            rx.cond(
                AppState.milestone_form_error != "",
                rx.text(
                    AppState.milestone_form_error,
                    size="2",
                    style={"color": styles.ACCENT_CRITICAL},
                ),
            ),
            rx.vstack(
                _label("Name *"),
                rx.input(
                    value=AppState.milestone_name_draft,
                    on_change=AppState.set_milestone_name_draft,
                    placeholder="Export Reliability",
                    max_length=MILESTONE_NAME_MAX_LENGTH,
                    width="100%",
                    custom_attrs={"aria-label": "Milestone name"},
                ),
                spacing="1",
                width="100%",
                align="stretch",
            ),
            rx.vstack(
                _label("Description"),
                rx.text_area(
                    value=AppState.milestone_description_draft,
                    on_change=AppState.set_milestone_description_draft,
                    placeholder="Optional details",
                    max_length=MILESTONE_DESCRIPTION_MAX_LENGTH,
                    resize="vertical",
                    min_height="96px",
                    width="100%",
                    custom_attrs={"aria-label": "Milestone description"},
                ),
                spacing="1",
                width="100%",
                align="stretch",
            ),
            rx.vstack(
                _label("Due date"),
                rx.input(
                    type="date",
                    value=AppState.milestone_due_draft,
                    on_change=AppState.set_milestone_due_draft,
                    width="100%",
                    custom_attrs={"aria-label": "Due date"},
                ),
                spacing="1",
                width="100%",
                align="stretch",
            ),
            rx.hstack(
                rx.spacer(),
                rx.button(
                    "Cancel",
                    type="button",
                    variant="outline",
                    size="2",
                    color_scheme="gray",
                    on_click=on_close,
                    disabled=AppState.is_saving_milestone,
                    style=styles.SECONDARY_BUTTON,
                ),
                rx.button(
                    rx.cond(AppState.is_saving_milestone, "Saving...", "Save"),
                    type="button",
                    variant="solid",
                    size="2",
                    disabled=AppState.is_saving_milestone,
                    style={**styles.PRIMARY_BUTTON, **styles.MUTATION_BUTTON},
                    on_click=AppState.save_milestone,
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
    )


def create_milestone_dialog() -> rx.Component:
    return rx.dialog.root(
        _milestone_form(
            "New Milestone",
            "Add a planning milestone. Issues can be assigned later.",
            AppState.close_create_milestone,
        ),
        open=AppState.show_create_milestone,
        on_open_change=AppState.set_create_milestone_open,
    )


def edit_milestone_dialog() -> rx.Component:
    return rx.dialog.root(
        _milestone_form(
            "Edit Milestone",
            "Update the selected milestone.",
            AppState.close_edit_milestone,
        ),
        open=AppState.show_edit_milestone,
        on_open_change=AppState.set_edit_milestone_open,
    )
