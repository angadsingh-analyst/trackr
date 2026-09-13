"""Statistic card for dashboard metrics."""

import reflex as rx

from trackr import styles


def stat_card(
    title: str,
    value,
    subtitle: str = "",
    accent: str | None = None,
    compact: bool = False,
) -> rx.Component:
    """Render a single dashboard metric card with an optional top accent."""
    card_style: dict = {
        **styles.PANEL,
        "transition": styles.TRANSITION,
        "height": "100%",
    }
    if accent:
        card_style["borderTop"] = f"3px solid {accent}"
    return rx.box(
        rx.text(
            title,
            class_name="text-xs font-medium",
            style={"color": styles.TEXT_SECONDARY},
        ),
        rx.heading(
            value,
            size="7",
            weight="medium",
            class_name="mt-1.5 break-words",
            style={"color": styles.TEXT_PRIMARY},
        ),
        rx.box(
            rx.cond(
                subtitle != "",
                rx.text(
                    subtitle,
                    class_name="text-xs",
                    style={"color": styles.TEXT_MUTED},
                ),
                rx.text(
                    " ",
                    class_name="text-xs",
                    style={"visibility": "hidden"},
                ),
            ),
            class_name="mt-1 min-h-4",
        ),
        class_name=(
            "h-full min-w-0 border px-4 py-3.5"
            if compact
            else "h-full min-w-0 border px-4 py-4"
        ),
        style=card_style,
    )
