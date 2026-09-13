"""Confirmation dialog for deleting an issue."""

import reflex as rx

from trackr import styles
from trackr.state import AppState


def delete_issue_dialog() -> rx.Component:
    """Ask for confirmation before deleting an issue."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(
                "Delete issue #",
                AppState.delete_issue_id.to_string(),
                "?",
            ),
            rx.vstack(
                rx.text(
                    '"',
                    AppState.delete_issue_title,
                    '" will be permanently deleted.',
                    size="2",
                    class_name="break-words",
                    style={"color": styles.TEXT_SECONDARY},
                ),
                rx.text(
                    "This action cannot be undone.",
                    size="2",
                    style={"color": styles.TEXT_MUTED},
                ),
                rx.hstack(
                    rx.spacer(),
                    rx.button(
                        "Cancel",
                        type="button",
                        variant="outline",
                        size="2",
                        color_scheme="gray",
                        on_click=AppState.close_delete_issue,
                        disabled=AppState.is_deleting_issue,
                        style=styles.SECONDARY_BUTTON,
                    ),
                    rx.button(
                        rx.cond(
                            AppState.is_deleting_issue,
                            "Deleting...",
                            "Delete Issue",
                        ),
                        type="button",
                        variant="solid",
                        size="2",
                        on_click=AppState.delete_issue,
                        disabled=AppState.is_deleting_issue,
                        style={**styles.DESTRUCTIVE_BUTTON, **styles.MUTATION_BUTTON},
                    ),
                    spacing="3",
                    width="100%",
                    justify="end",
                    wrap="wrap",
                    class_name="mt-4",
                ),
                spacing="3",
                width="100%",
                align="stretch",
            ),
            style=styles.DIALOG_DELETE_SURFACE,
        ),
        open=AppState.show_delete_issue,
        on_open_change=AppState.set_delete_issue_open,
    )
