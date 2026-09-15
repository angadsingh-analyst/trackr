"""Activity timeline for the issue detail page."""

import reflex as rx

from trackr import styles
from trackr.constants import (
    TIMELINE_CATEGORIES,
    TIMELINE_CATEGORY_LIFECYCLE,
    TIMELINE_CATEGORY_WORKFLOW,
)
from trackr.state import AppState


def _category_dot(category):
    return rx.cond(
        category == TIMELINE_CATEGORY_WORKFLOW,
        styles.ACCENT,
        rx.cond(
            category == TIMELINE_CATEGORY_LIFECYCLE,
            styles.TEXT_MUTED,
            styles.TEXT_SECONDARY,
        ),
    )


def _timeline_chip(label: str) -> rx.Component:
    is_active = AppState.detail_timeline_filter == label
    return rx.button(
        label,
        size="1",
        variant="outline",
        on_click=AppState.set_detail_timeline_filter(label),
        custom_attrs={"aria-pressed": rx.cond(is_active, "true", "false")},
        style={
            **styles.BUTTON_BASE,
            "paddingInline": "0.75rem",
            "paddingBlock": "0.25rem",
            "fontWeight": rx.cond(is_active, "medium", "regular"),
            "backgroundColor": rx.cond(is_active, styles.ACCENT_TINT, "transparent"),
            "color": rx.cond(is_active, styles.ACCENT, styles.TEXT_SECONDARY),
            "borderColor": rx.cond(is_active, styles.ACCENT, "transparent"),
            "_hover": {
                "backgroundColor": rx.cond(
                    is_active, styles.ACCENT_TINT, styles.BG_SECONDARY
                ),
                "color": rx.cond(is_active, styles.ACCENT, styles.TEXT_PRIMARY),
                "borderColor": rx.cond(is_active, styles.ACCENT, "transparent"),
            },
        },
    )


def _activity_item(row: dict) -> rx.Component:
    return rx.box(
        rx.box(
            class_name="timeline-line absolute bottom-0 left-[3px] top-3 w-px",
            style={"backgroundColor": styles.CHART_GRID},
        ),
        rx.box(
            class_name="absolute left-0 top-1.5 z-[1] h-2 w-2 rounded-full",
            style={"backgroundColor": _category_dot(row["category"])},
        ),
        rx.vstack(
            rx.text(
                row["summary"],
                size="2",
                weight="medium",
                style={"color": styles.TEXT_PRIMARY},
            ),
            rx.cond(
                row["show_values"],
                rx.text(
                    row["old_value"],
                    " → ",
                    row["new_value"],
                    size="1",
                    class_name="break-words",
                    style={"color": styles.TEXT_SECONDARY},
                ),
            ),
            rx.text(
                row["time_label"],
                "  ·  ",
                row["category"],
                size="1",
                style={"color": styles.TEXT_MUTED},
            ),
            spacing="1",
            align="start",
            class_name="min-w-0 pb-4 pl-5",
        ),
        class_name="relative last:[&_.timeline-line]:hidden",
        width="100%",
    )


def _timeline_row(row: dict) -> rx.Component:
    return rx.cond(
        row["kind"] == "heading",
        rx.text(
            row["date_label"],
            size="1",
            weight="medium",
            class_name="pb-2 pt-4 first:pt-0",
            style={"color": styles.TEXT_SECONDARY},
        ),
        _activity_item(row),
    )


def activity_list() -> rx.Component:
    """Muted timeline of persisted issue activity, grouped by calendar date."""
    return rx.box(
        rx.flex(
            rx.text(
                "Activity",
                size="1",
                weight="medium",
                style={"color": styles.TEXT_MUTED},
            ),
            rx.flex(
                *[_timeline_chip(label) for label in TIMELINE_CATEGORIES],
                wrap="wrap",
                align="center",
                gap="1",
            ),
            justify="between",
            align="center",
            wrap="wrap",
            gap="3",
            width="100%",
        ),
        rx.cond(
            AppState.detail_timeline_items.length() > 0,
            rx.vstack(
                rx.foreach(AppState.detail_timeline_items, _timeline_row),
                spacing="0",
                width="100%",
                class_name="mt-3",
            ),
            rx.text(
                AppState.detail_timeline_empty_text,
                size="2",
                class_name="mt-3",
                style={"color": styles.TEXT_SECONDARY},
            ),
        ),
        class_name="border px-6 py-5",
        style=styles.PANEL,
        width="100%",
    )
