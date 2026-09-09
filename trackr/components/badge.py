"""Small status and priority badges."""

import reflex as rx

from trackr import styles


def _badge(label: rx.Var[str] | str, color: str) -> rx.Component:
    return rx.box(
        rx.text(label, size="1", weight="medium"),
        class_name="inline-flex rounded-sm border px-2 py-0.5",
        style={
            "color": color,
            "borderColor": styles.BORDER,
            "backgroundColor": styles.BG_PAGE,
        },
    )


def status_badge(status: rx.Var[str] | str) -> rx.Component:
    """Muted badge for issue status."""
    return _badge(status, styles.TEXT_SECONDARY)


def priority_badge(priority: rx.Var[str] | str) -> rx.Component:
    """Badge that highlights Critical issues only."""
    return rx.cond(
        priority == "Critical",
        _badge(priority, styles.ACCENT_CRITICAL),
        _badge(priority, styles.TEXT_SECONDARY),
    )


def category_badge(category: rx.Var[str] | str) -> rx.Component:
    """Muted badge for issue category."""
    return _badge(category, styles.TEXT_SECONDARY)
