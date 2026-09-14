"""Activity timeline for the issue detail page."""

import reflex as rx

from trackr import styles
from trackr.activity import ActivityRow
from trackr.constants import ACTIVITY_ARCHIVED, ACTIVITY_CREATED, ACTIVITY_RESTORED
from trackr.state import AppState


def _dot_color(row: ActivityRow):
    return rx.cond(
        row["event_type"] == ACTIVITY_CREATED,
        styles.ACCENT,
        rx.cond(
            row["event_type"] == ACTIVITY_ARCHIVED,
            styles.TEXT_MUTED,
            rx.cond(
                row["event_type"] == ACTIVITY_RESTORED,
                styles.TEXT_MUTED,
                rx.cond(
                    row["field_name"] == "status",
                    rx.cond(
                        row["new_value"] == "Open",
                        styles.STATUS_OPEN_FG,
                        rx.cond(
                            row["new_value"] == "In Progress",
                            styles.STATUS_IN_PROGRESS_FG,
                            rx.cond(
                                row["new_value"] == "Resolved",
                                styles.STATUS_RESOLVED_FG,
                                styles.TEXT_SECONDARY,
                            ),
                        ),
                    ),
                    rx.cond(
                        row["field_name"] == "priority",
                        rx.cond(
                            row["new_value"] == "Critical",
                            styles.PRIORITY_CRITICAL_FG,
                            rx.cond(
                                row["new_value"] == "High",
                                styles.PRIORITY_HIGH_FG,
                                styles.TEXT_SECONDARY,
                            ),
                        ),
                        styles.TEXT_SECONDARY,
                    ),
                ),
            ),
        ),
    )


def _activity_item(row: ActivityRow) -> rx.Component:
    return rx.box(
        rx.box(
            class_name="timeline-line absolute bottom-0 left-[3px] top-3 w-px",
            style={"backgroundColor": styles.CHART_GRID},
        ),
        rx.box(
            class_name="absolute left-0 top-1.5 z-[1] h-2 w-2 rounded-full",
            style={"backgroundColor": _dot_color(row)},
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
                row["created_at"],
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
                spacing="0",
                width="100%",
                class_name="mt-3",
            ),
            rx.text(
                "No activity recorded yet.",
                size="2",
                class_name="mt-3",
                style={"color": styles.TEXT_SECONDARY},
            ),
        ),
        class_name="border px-6 py-5",
        style=styles.PANEL,
        width="100%",
    )
