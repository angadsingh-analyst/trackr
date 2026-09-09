"""Activity timeline for the issue detail page."""

import reflex as rx

from trackr import styles
from trackr.activity import ActivityRow
from trackr.state import AppState


def _activity_item(row: ActivityRow) -> rx.Component:
    return rx.hstack(
        rx.box(
            class_name="mt-1.5 h-2 w-2 shrink-0 rounded-full",
            style={"backgroundColor": styles.BORDER},
        ),
        rx.vstack(
            rx.text(
                row["created_at"],
                size="1",
                style={"color": styles.TEXT_MUTED},
            ),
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
                    size="2",
                    style={"color": styles.TEXT_SECONDARY},
                ),
            ),
            spacing="1",
            align="start",
        ),
        spacing="3",
        align="start",
        width="100%",
    )


def activity_list() -> rx.Component:
    """Muted timeline of persisted issue activity."""
    return rx.box(
        rx.text(
            "Activity",
            size="1",
            weight="medium",
            style={"color": styles.TEXT_MUTED},
        ),
        rx.cond(
            AppState.detail_activity.length() > 0,
            rx.vstack(
                rx.foreach(AppState.detail_activity, _activity_item),
                spacing="4",
                width="100%",
                class_name="mt-4",
            ),
            rx.text(
                "No activity recorded yet.",
                size="2",
                class_name="mt-4",
                style={"color": styles.TEXT_MUTED},
            ),
        ),
        class_name="rounded-md border p-6",
        style={
            "backgroundColor": styles.BG_SURFACE,
            "borderColor": styles.BORDER,
        },
        width="100%",
    )
