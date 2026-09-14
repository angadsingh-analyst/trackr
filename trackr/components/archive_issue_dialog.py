"""Confirmation dialog for archiving an issue."""

import reflex as rx

from trackr import styles
from trackr.state import AppState


def archive_issue_dialog() -> rx.Component:
    """Ask for confirmation before archiving an issue."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title("Archive issue?"),
            rx.vstack(
                rx.text(
                    "This removes it from active views. You can restore it later.",
                    size="2",
                    class_name="break-words",
                    style={"color": styles.TEXT_SECONDARY},
                ),
                rx.hstack(
                    rx.spacer(),
                    rx.button(
                        "Cancel",
                        type="button",
                        variant="outline",
                        size="2",
                        color_scheme="gray",
                        on_click=AppState.close_archive_issue,
                        disabled=AppState.is_archiving_issue,
                        style=styles.SECONDARY_BUTTON,
                    ),
                    rx.button(
                        rx.cond(
                            AppState.is_archiving_issue,
                            "Archiving...",
                            "Archive Issue",
                        ),
                        type="button",
                        variant="solid",
                        size="2",
                        on_click=AppState.archive_issue,
                        disabled=AppState.is_archiving_issue,
                        style={**styles.PRIMARY_BUTTON, **styles.MUTATION_BUTTON},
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
            style=styles.DIALOG_SURFACE,
        ),
        open=AppState.show_archive_issue,
        on_open_change=AppState.set_archive_issue_open,
    )
