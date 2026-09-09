"""Database-backed analytics page."""

import reflex as rx

from trackr import styles
from trackr.analytics import (
    ActiveIssueRow,
    AssigneeRow,
    OldestRow,
    ResolutionPriorityRow,
)
from trackr.components.loading import loading_indicator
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


def _bar_chart(data, data_key: str = "count", allow_decimals: bool = False) -> rx.Component:
    return rx.recharts.bar_chart(
        rx.recharts.cartesian_grid(stroke_dasharray="3 3", stroke=styles.BORDER),
        rx.recharts.bar(data_key=data_key, fill=styles.TEXT_PRIMARY),
        rx.recharts.x_axis(data_key="label"),
        rx.recharts.y_axis(allow_decimals=allow_decimals),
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


def _oldest_row(row: OldestRow) -> rx.Component:
    return rx.box(
        rx.link(
            rx.text(
                "#",
                row["id"],
                "  ",
                row["title"],
                size="2",
                weight="medium",
                style={"color": styles.TEXT_PRIMARY},
            ),
            href="/issues/" + row["id"].to_string(),
            underline="none",
        ),
        rx.text(
            row["priority"],
            " · ",
            row["status"],
            size="1",
            class_name="mt-1",
            style={"color": styles.TEXT_SECONDARY},
        ),
        rx.text(
            row["age_days"],
            " days",
            size="1",
            class_name="mt-1",
            style={"color": styles.TEXT_MUTED},
        ),
        class_name="border-b py-3 last:border-b-0",
        style={"borderColor": styles.BORDER},
    )


def _active_row(row: ActiveIssueRow) -> rx.Component:
    return rx.flex(
        rx.link(
            rx.text(
                row["title"],
                size="2",
                style={"color": styles.TEXT_PRIMARY},
            ),
            href="/issues/" + row["id"].to_string(),
            underline="none",
            class_name="min-w-0",
        ),
        rx.text(
            row["activity_count"],
            size="2",
            weight="medium",
            style={"color": styles.TEXT_SECONDARY},
        ),
        justify="between",
        align="center",
        gap="4",
        class_name="border-b py-3 last:border-b-0",
        style={"borderColor": styles.BORDER},
    )


def _priority_resolution_row(row: ResolutionPriorityRow) -> rx.Component:
    return rx.flex(
        rx.text(
            row["label"],
            size="2",
            style={"color": styles.TEXT_PRIMARY},
        ),
        rx.cond(
            row["hours"] != None,
            rx.text(
                row["hours"],
                " hours",
                size="2",
                style={"color": styles.TEXT_SECONDARY},
            ),
            rx.text("—", size="2", style={"color": styles.TEXT_MUTED}),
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
            "Workload, resolution, and activity across every issue.",
            size="2",
            class_name="mt-2",
            style={"color": styles.TEXT_SECONDARY},
        ),
        rx.cond(
            AppState.analytics_loaded,
            rx.vstack(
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
            stat_card(
                "Median Resolution Time",
                AppState.analytics_median_resolution_label,
            ),
            rx.box(
                stat_card(
                    "Critical Unresolved",
                    AppState.analytics_critical_unresolved,
                ),
                rx.text(
                    AppState.analytics_critical_unresolved_rate_label,
                    size="1",
                    class_name="mt-2",
                    style={"color": styles.TEXT_MUTED},
                ),
            ),
            stat_card("Reopened Issues", AppState.analytics_reopened_issues),
            columns=rx.breakpoints(initial="1", sm="2", lg="3"),
            spacing="4",
            width="100%",
        ),
        rx.grid(
            _panel(
                _panel_title("Issue Aging"),
                rx.text(
                    "Currently unresolved issues by age.",
                    size="1",
                    class_name="mt-1",
                    style={"color": styles.TEXT_MUTED},
                ),
                rx.box(_bar_chart(AppState.issue_aging), class_name="mt-4"),
            ),
            _panel(
                _panel_title("Oldest Unresolved Issues"),
                rx.cond(
                    AppState.oldest_unresolved.length() > 0,
                    rx.box(
                        rx.foreach(AppState.oldest_unresolved, _oldest_row),
                        class_name="mt-2",
                    ),
                    rx.text(
                        "No unresolved issues.",
                        size="2",
                        class_name="mt-4",
                        style={"color": styles.TEXT_SECONDARY},
                    ),
                ),
            ),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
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
        _panel(
            _panel_title("Created vs Resolved Over Time"),
            rx.cond(
                AppState.created_vs_resolved.length() > 0,
                rx.recharts.line_chart(
                    rx.recharts.cartesian_grid(
                        stroke_dasharray="3 3",
                        stroke=styles.BORDER,
                    ),
                    rx.recharts.line(
                        data_key="created",
                        name="Created",
                        type_="monotone",
                        stroke=styles.TEXT_PRIMARY,
                    ),
                    rx.recharts.line(
                        data_key="resolved",
                        name="Resolved",
                        type_="monotone",
                        stroke=styles.TEXT_SECONDARY,
                    ),
                    rx.recharts.x_axis(data_key="period"),
                    rx.recharts.y_axis(allow_decimals=False),
                    rx.recharts.legend(),
                    rx.recharts.graphing_tooltip(),
                    data=AppState.created_vs_resolved,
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
        rx.grid(
            _panel(
                _panel_title("Resolution Time by Priority"),
                rx.box(
                    rx.foreach(
                        AppState.resolution_by_priority,
                        _priority_resolution_row,
                    ),
                    class_name="mt-2",
                ),
                rx.cond(
                    AppState.resolution_by_priority_chart.length() > 0,
                    rx.box(
                        _bar_chart(
                            AppState.resolution_by_priority_chart,
                            data_key="hours",
                            allow_decimals=True,
                        ),
                        class_name="mt-4",
                    ),
                    rx.box(),
                ),
            ),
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
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
        ),
        rx.grid(
            _panel(
                _panel_title("Priority Distribution"),
                rx.box(_bar_chart(AppState.priority_breakdown), class_name="mt-4"),
            ),
            _panel(
                _panel_title("Category Distribution"),
                rx.box(_bar_chart(AppState.category_breakdown), class_name="mt-4"),
            ),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
        ),
        rx.grid(
            _panel(
                _panel_title("Activity"),
                rx.text(
                    "Status Changes",
                    size="2",
                    class_name="mt-4",
                    style={"color": styles.TEXT_SECONDARY},
                ),
                rx.heading(
                    AppState.analytics_status_changes,
                    size="6",
                    weight="medium",
                    class_name="mt-1",
                    style={"color": styles.TEXT_PRIMARY},
                ),
            ),
            _panel(
                _panel_title("Most Active Issues"),
                rx.cond(
                    AppState.most_active_issues.length() > 0,
                    rx.box(
                        rx.foreach(AppState.most_active_issues, _active_row),
                        class_name="mt-2",
                    ),
                    rx.text(
                        "No issue activity yet.",
                        size="2",
                        class_name="mt-4",
                        style={"color": styles.TEXT_SECONDARY},
                    ),
                ),
            ),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
        ),
                spacing="6",
                width="100%",
                align="stretch",
            ),
            loading_indicator(),
        ),
        spacing="6",
        width="100%",
        align="stretch",
    )
