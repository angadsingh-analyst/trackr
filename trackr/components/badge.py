"""Small status and priority badges."""

import reflex as rx

from trackr import styles


def _badge(label: rx.Var[str] | str, color: str, background: str) -> rx.Component:
    return rx.box(
        rx.text(label, size="1", weight="medium"),
        class_name="inline-flex rounded-sm border px-2 py-0.5",
        style={
            "color": color,
            "borderColor": background,
            "backgroundColor": background,
        },
    )


def status_badge(status: rx.Var[str] | str) -> rx.Component:
    """Semantic badge for issue status."""
    return rx.cond(
        status == "Open",
        _badge(status, styles.STATUS_OPEN_FG, styles.STATUS_OPEN_BG),
        rx.cond(
            status == "In Progress",
            _badge(
                status,
                styles.STATUS_IN_PROGRESS_FG,
                styles.STATUS_IN_PROGRESS_BG,
            ),
            _badge(status, styles.STATUS_RESOLVED_FG, styles.STATUS_RESOLVED_BG),
        ),
    )


def priority_badge(priority: rx.Var[str] | str) -> rx.Component:
    """Semantic badge for issue priority."""
    return rx.cond(
        priority == "Critical",
        _badge(priority, styles.PRIORITY_CRITICAL_FG, styles.PRIORITY_CRITICAL_BG),
        rx.cond(
            priority == "High",
            _badge(priority, styles.PRIORITY_HIGH_FG, styles.PRIORITY_HIGH_BG),
            rx.cond(
                priority == "Medium",
                _badge(
                    priority,
                    styles.PRIORITY_MEDIUM_FG,
                    styles.PRIORITY_MEDIUM_BG,
                ),
                _badge(priority, styles.PRIORITY_LOW_FG, styles.PRIORITY_LOW_BG),
            ),
        ),
    )


def category_badge(category: rx.Var[str] | str) -> rx.Component:
    """Muted badge for issue category."""
    return _badge(category, styles.TEXT_SECONDARY, styles.BG_SECONDARY)
