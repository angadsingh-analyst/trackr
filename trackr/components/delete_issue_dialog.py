"""Confirmation dialog for deleting an issue."""

import reflex as rx

from trackr import styles
from trackr.state import AppState


def delete_issue_dialog() -> rx.Component:
    """Ask for confirmation before deleting an issue."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title("Delete issue?"),
            rx.vstack(
                rx.text(
                    '"',
                    AppState.delete_issue_title,
                    '" will be permanently deleted.',
                    size="2",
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
                        color_scheme="gray",
                        on_click=AppState.close_delete_issue,
                    ),
                    rx.button(
                        "Delete Issue",
                        type="button",
                        variant="solid",
                        on_click=AppState.delete_issue,
                        style={
                            "backgroundColor": styles.ACCENT_CRITICAL,
                            "color": styles.BG_SURFACE,
                        },
                    ),
                    spacing="3",
                    width="100%",
                    justify="end",
                    class_name="mt-4",
                ),
                spacing="3",
                width="100%",
                align="stretch",
            ),
            max_width="420px",
        ),
        open=AppState.show_delete_issue,
        on_open_change=AppState.set_delete_issue_open,
    )
