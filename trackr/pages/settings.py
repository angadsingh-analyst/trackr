"""Settings page placeholder."""

import reflex as rx

from trackr import styles
from trackr.template import template


@rx.page(route="/settings", title="Settings")
@template
def settings() -> rx.Component:
    """Placeholder for application settings."""
    return rx.box(
        rx.heading(
            "Settings",
            size="5",
            weight="medium",
            style={"color": styles.TEXT_PRIMARY},
        ),
        rx.text(
            "Workspace preferences and configuration will be added in a "
            "future milestone.",
            size="2",
            class_name="mt-3 max-w-xl leading-relaxed",
            style={"color": styles.TEXT_SECONDARY},
        ),
        class_name="rounded-md border p-8",
        style={
            "backgroundColor": styles.BG_SURFACE,
            "borderColor": styles.BORDER,
        },
    )
