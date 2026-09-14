"""Link an existing Issue as a subtask."""

import reflex as rx

from trackr import styles
from trackr.state import AppState


def link_subtask_dialog() -> rx.Component:
    """Choose an existing top-level Issue to nest under the current parent."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title("Add existing issue as subtask"),
            rx.dialog.description(
                "Only active top-level issues without their own subtasks can be linked."
            ),
            rx.vstack(
                rx.cond(
                    AppState.link_subtask_error != "",
                    rx.text(
                        AppState.link_subtask_error,
                        size="2",
                        style={"color": styles.ACCENT_CRITICAL},
                    ),
                ),
                rx.vstack(
                    rx.text("Issue *", size="2", weight="medium"),
                    rx.select(
                        AppState.link_subtask_labels,
                        value=AppState.link_subtask_label,
                        on_change=AppState.set_link_subtask_label,
                        position="popper",
                        size="2",
                        width="100%",
                        custom_attrs={"aria-label": "Issue to add as subtask"},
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
                        on_click=AppState.close_link_subtask,
                        disabled=AppState.is_linking_subtask,
                        style=styles.SECONDARY_BUTTON,
                    ),
                    rx.button(
                        rx.cond(
                            AppState.is_linking_subtask,
                            "Adding...",
                            "Add subtask",
                        ),
                        type="button",
                        variant="solid",
                        size="2",
                        on_click=AppState.save_link_subtask,
                        disabled=AppState.is_linking_subtask,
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
        open=AppState.show_link_subtask,
        on_open_change=AppState.set_link_subtask_open,
    )
