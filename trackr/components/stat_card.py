"""Statistic card for dashboard metrics."""

import reflex as rx

from trackr import styles


def stat_card(
    title: str,
    value,
    subtitle: str = "",
    accent: str | None = None,
) -> rx.Component:
    """Render a single dashboard metric card with an optional top accent."""
    card_style: dict = {
        "backgroundColor": styles.BG_SURFACE,
        "borderColor": styles.BORDER,
        "transition": styles.TRANSITION,
    }
    if accent:
        card_style["borderTop"] = f"3px solid {accent}"
    return rx.box(
        rx.text(
            title,
            class_name="text-sm font-medium",
            style={"color": styles.TEXT_SECONDARY},
        ),
        rx.heading(
            value,
            size="8",
            weight="medium",
            class_name="mt-2",
            style={"color": styles.TEXT_PRIMARY},
        ),
        rx.cond(
            subtitle != "",
            rx.text(
                subtitle,
                class_name="mt-1 text-xs",
                style={"color": styles.TEXT_MUTED},
            ),
        ),
        class_name="rounded-md border p-6",
        style=card_style,
    )
