"""Database-backed analytics page."""

import reflex as rx

from trackr import styles
from trackr.analytics import AssigneeRow
from trackr.components.stat_card import stat_card
from trackr.state import AppState
from trackr.template import template


def _panel(*children) -> rx.Component:
    return rx.box(
        *children,
        class_name="rounded-md border p-6",
        style={
            "backgroundColor": styles.BG_SURFACE,
            "borderColor": styles.BORDER,
        },
        width="100%",
    )


def _panel_title(text: str) -> rx.Component:
    return rx.heading(
        text,
        size="4",
        weight="medium",
        style={"color": styles.TEXT_PRIMARY},
    )


def _bar_chart(data) -> rx.Component:
    return rx.recharts.bar_chart(
        rx.recharts.cartesian_grid(stroke_dasharray="3 3", stroke=styles.BORDER),
        rx.recharts.bar(data_key="count", fill=styles.TEXT_PRIMARY),
        rx.recharts.x_axis(data_key="label"),
        rx.recharts.y_axis(allow_decimals=False),
        rx.recharts.graphing_tooltip(),
        data=data,
        height=280,
        width="100%",
    )


def _status_column(title: str, value) -> rx.Component:
    return rx.box(
        rx.text(title, size="2", style={"color": styles.TEXT_SECONDARY}),
        rx.heading(
            value,
            size="6",
            weight="medium",
            class_name="mt-2",
            style={"color": styles.TEXT_PRIMARY},
        ),
        class_name="flex-1",
    )


def _assignee_row(row: AssigneeRow) -> rx.Component:
    return rx.flex(
        rx.text(
            row["assignee"],
            size="2",
            style={"color": styles.TEXT_PRIMARY},
        ),
        rx.text(
            row["count"],
            size="2",
            weight="medium",
            style={"color": styles.TEXT_SECONDARY},
        ),
        justify="between",
        align="center",
        class_name="border-b py-3 last:border-b-0",
        style={"borderColor": styles.BORDER},
    )


@rx.page(route="/analytics", title="Analytics", on_load=AppState.load_analytics_data)
@template
def analytics() -> rx.Component:
    """Operational analytics for the full issue database."""
    return rx.vstack(
        rx.heading(
            "Analytics",
            size="5",
            weight="medium",
            style={"color": styles.TEXT_PRIMARY},
        ),
        rx.text(
            "Totals, distributions, and workload across every issue.",
            size="2",
            class_name="mt-2",
            style={"color": styles.TEXT_SECONDARY},
        ),
        rx.grid(
            stat_card("Total Issues", AppState.analytics_total_issues),
            stat_card("Open", AppState.analytics_open_issues),
            stat_card("In Progress", AppState.analytics_in_progress_issues),
            stat_card("Resolved", AppState.analytics_resolved_issues),
            stat_card("Resolution Rate", AppState.analytics_resolution_rate_label),
            stat_card(
                "Avg Resolution Time",
                AppState.analytics_avg_resolution_label,
            ),
            columns=rx.breakpoints(initial="1", sm="2", lg="3"),
            spacing="4",
            width="100%",
        ),
        rx.grid(
            _panel(
                _panel_title("Status Distribution"),
                rx.flex(
                    _status_column("Open", AppState.analytics_open_issues),
                    _status_column(
                        "In Progress",
                        AppState.analytics_in_progress_issues,
                    ),
                    _status_column(
                        "Resolved",
                        AppState.analytics_resolved_issues,
                    ),
                    class_name="mt-6",
                    gap="4",
                    wrap="wrap",
                    width="100%",
                ),
            ),
            _panel(
                _panel_title("Priority Distribution"),
                rx.box(_bar_chart(AppState.priority_breakdown), class_name="mt-4"),
            ),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
        ),
        _panel(
            _panel_title("Category Distribution"),
            rx.box(_bar_chart(AppState.category_breakdown), class_name="mt-4"),
        ),
        _panel(
            _panel_title("Issues Created Over Time"),
            rx.cond(
                AppState.issues_over_time.length() > 0,
                rx.recharts.area_chart(
                    rx.recharts.cartesian_grid(
                        stroke_dasharray="3 3",
                        stroke=styles.BORDER,
                    ),
                    rx.recharts.area(
                        data_key="count",
                        type_="monotone",
                        stroke=styles.TEXT_PRIMARY,
                        fill=styles.BORDER,
                    ),
                    rx.recharts.x_axis(data_key="period"),
                    rx.recharts.y_axis(allow_decimals=False),
                    rx.recharts.graphing_tooltip(),
                    data=AppState.issues_over_time,
                    height=280,
                    width="100%",
                ),
                rx.text(
                    "No analytics data yet.",
                    size="2",
                    class_name="mt-4",
                    style={"color": styles.TEXT_SECONDARY},
                ),
            ),
        ),
        _panel(
            _panel_title("Active Issues by Assignee"),
            rx.cond(
                AppState.assignee_workload.length() > 0,
                rx.box(
                    rx.foreach(AppState.assignee_workload, _assignee_row),
                    class_name="mt-2",
                ),
                rx.text(
                    "No analytics data yet.",
                    size="2",
                    class_name="mt-4",
                    style={"color": styles.TEXT_SECONDARY},
                ),
            ),
        ),
        spacing="6",
        width="100%",
        align="stretch",
    )
