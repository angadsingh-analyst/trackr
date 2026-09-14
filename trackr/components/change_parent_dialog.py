"""Change the parent of the current child Issue."""

import reflex as rx

from trackr import styles
from trackr.state import AppState


def change_parent_dialog() -> rx.Component:
    """Choose a new top-level parent for the current child."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title("Change parent"),
            rx.dialog.description(
                "Move this subtask under a different top-level issue."
            ),
            rx.vstack(
                rx.cond(
                    AppState.change_parent_error != "",
                    rx.text(
                        AppState.change_parent_error,
                        size="2",
                        style={"color": styles.ACCENT_CRITICAL},
                    ),
                ),
                rx.vstack(
                    rx.text("New parent *", size="2", weight="medium"),
                    rx.select(
                        AppState.change_parent_labels,
                        value=AppState.change_parent_label,
                        on_change=AppState.set_change_parent_label,
                        position="popper",
                        size="2",
                        width="100%",
                        custom_attrs={"aria-label": "New parent issue"},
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
                        on_click=AppState.close_change_parent,
                        disabled=AppState.is_changing_parent,
                        style=styles.SECONDARY_BUTTON,
                    ),
                    rx.button(
                        rx.cond(
                            AppState.is_changing_parent,
                            "Saving...",
                            "Change parent",
                        ),
                        type="button",
                        variant="solid",
                        size="2",
                        on_click=AppState.save_change_parent,
                        disabled=AppState.is_changing_parent,
                        style={**styles.PRIMARY_BUTTON, **styles.MUTATION_BUTTON},
                    ),
                    spacing="3",
                    width="100%",
                    justify="end",
                    wrap="wrap",
                    class_name="mt-2",
                ),
                spacing="4",
                width="100%",
                align="stretch",
            ),
            style=styles.DIALOG_SURFACE,
        ),
        open=AppState.show_change_parent,
        on_open_change=AppState.set_change_parent_open,
    )
