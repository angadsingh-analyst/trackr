"""Top header bar."""

import reflex as rx

from trackr import styles
from trackr.state import AppState


def navbar() -> rx.Component:
    """Page header with title and a short product line."""
    return rx.box(
        rx.hstack(
            rx.vstack(
                rx.heading(
                    AppState.page_title,
                    size="6",
                    weight="medium",
                    style={"color": styles.TEXT_PRIMARY},
                ),
                rx.text(
                    "Track and manage software issues.",
                    size="1",
                    style={"color": styles.TEXT_MUTED},
                ),
                spacing="1",
                align="start",
            ),
            width="100%",
            align="center",
        ),
        class_name="border-b px-6 py-5 lg:px-10",
        style={
            "backgroundColor": styles.BG_SURFACE,
            "borderColor": styles.BORDER,
        },
    )
