"""Small in-page loading indicator."""

import reflex as rx

from trackr import styles


def loading_indicator() -> rx.Component:
    """Compact spinner used for initial page loads."""
    return rx.hstack(
        rx.spinner(size="2"),
        rx.text(
            "Loading...",
            size="2",
            style={"color": styles.TEXT_SECONDARY},
        ),
        spacing="3",
        align="center",
        class_name="py-8",
    )
