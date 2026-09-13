"""Database-backed analytics page."""

import reflex as rx
from reflex.vars.function import FunctionStringVar

from trackr import styles
from trackr.analytics import (
    ActiveIssueRow,
    AssigneeRow,
    OldestRow,
)
from trackr.components.loading import loading_indicator
from trackr.components.stat_card import stat_card
from trackr.state import AppState
from trackr.template import template

_TICK = {"fontSize": 11, "fill": styles.CHART_TICK}
_SOFT_CURSOR = {"fill": styles.ACCENT_TINT, "stroke": "transparent"}
_LINE_CURSOR = {"stroke": styles.BORDER, "fill": "transparent"}
_CHART_BODY_STYLE = {"minHeight": "20rem"}
_TREND_BODY_STYLE = {"minHeight": "16rem"}
_TREND_CHART_HEIGHT = 300

_ISSUE_COUNT_FORMATTER = FunctionStringVar.create(
    "((value) => { const n = Number(value); "
    "return [n === 1 ? '1 issue' : `${n} issues`, '']; })"
)
_DURATION_FORMATTER = FunctionStringVar.create(
    "((value) => { const n = Number(value); "
    "if (Number.isNaN(n)) return ['—', '']; "
    "if (n < 48) return [n === 1 ? '1 hour' : `${n} hours`, '']; "
    "const days = n / 24; "
    "return [days === 1 ? '1 day' : `${days.toFixed(1)} days`, '']; })"
)
_TREND_FORMATTER = FunctionStringVar.create(
    "((value, name) => [String(value), name])"
)


def _chart_panel(*children) -> rx.Component:
    return rx.box(
        *children,
        class_name="flex h-full min-w-0 flex-col overflow-hidden border px-6 py-5",
        style=styles.PANEL,
        width="100%",
        height="100%",
    )


def _list_panel(*children) -> rx.Component:
    return rx.box(
        *children,
        class_name="flex h-full min-w-0 flex-col overflow-hidden border px-6 py-5",
        style=styles.PANEL,
        width="100%",
        height="100%",
    )


def _full_panel(*children) -> rx.Component:
    return rx.box(
        *children,
        class_name="flex min-w-0 flex-col overflow-hidden border px-6 py-5",
        style=styles.PANEL,
        width="100%",
    )


def _chart_body(*children, min_style: dict | None = None) -> rx.Component:
    return rx.box(
        *children,
        class_name="mt-3 min-h-0 w-full min-w-0 flex-1",
        style=min_style or _CHART_BODY_STYLE,
        width="100%",
        height="100%",
    )


def _panel_title(text: str) -> rx.Component:
    return rx.heading(
        text,
        size="3",
        weight="medium",
        style={"color": styles.TEXT_PRIMARY},
    )


def _panel_heading(title: str, subtitle: str) -> rx.Component:
    return rx.box(
        _panel_title(title),
        rx.text(
            subtitle,
            size="1",
            class_name="mt-1",
            style={"color": styles.TEXT_MUTED},
        ),
        class_name="shrink-0",
    )


def _count_tooltip() -> rx.Component:
    return rx.recharts.graphing_tooltip(
        cursor=_SOFT_CURSOR,
        separator="",
        is_animation_active=False,
        content_style=styles.CHART_TOOLTIP_CONTENT,
        label_style=styles.CHART_TOOLTIP_LABEL,
        item_style=styles.CHART_TOOLTIP_ITEM,
        custom_attrs={"formatter": _ISSUE_COUNT_FORMATTER},
    )


def _duration_tooltip() -> rx.Component:
    return rx.recharts.graphing_tooltip(
        cursor=_SOFT_CURSOR,
        separator="",
        is_animation_active=False,
        content_style=styles.CHART_TOOLTIP_CONTENT,
        label_style=styles.CHART_TOOLTIP_LABEL,
        item_style=styles.CHART_TOOLTIP_ITEM,
        custom_attrs={"formatter": _DURATION_FORMATTER},
    )


def _trend_tooltip() -> rx.Component:
    return rx.recharts.graphing_tooltip(
        cursor=_LINE_CURSOR,
        separator=": ",
        is_animation_active=False,
        content_style=styles.CHART_TOOLTIP_CONTENT,
        label_style=styles.CHART_TOOLTIP_LABEL,
        item_style=styles.CHART_TOOLTIP_ITEM,
        custom_attrs={"formatter": _TREND_FORMATTER},
    )


def _vertical_bar_chart(
    data,
    data_key: str = "count",
    allow_decimals: bool = False,
) -> rx.Component:
    tooltip = _duration_tooltip() if data_key == "hours" else _count_tooltip()
    return rx.recharts.bar_chart(
        rx.recharts.cartesian_grid(
            stroke_dasharray="3 3",
            stroke=styles.CHART_GRID,
            vertical=False,
        ),
        rx.recharts.bar(
            data_key=data_key,
            fill=styles.ACCENT,
            radius=[3, 3, 0, 0],
            max_bar_size=48,
            name="",
        ),
        rx.recharts.x_axis(
            data_key="label",
            interval=0,
            tick=_TICK,
            axis_line=False,
            tick_line=False,
        ),
        rx.recharts.y_axis(
            allow_decimals=allow_decimals,
            tick=_TICK,
            axis_line=False,
            tick_line=False,
            width=28,
        ),
        tooltip,
        data=data,
        bar_category_gap="22%",
        margin={"top": 8, "right": 8, "left": 0, "bottom": 0},
        height="100%",
        width="100%",
    )


def _horizontal_bar_chart(data) -> rx.Component:
    return rx.recharts.bar_chart(
        rx.recharts.cartesian_grid(
            stroke_dasharray="3 3",
            stroke=styles.CHART_GRID,
            horizontal=False,
            vertical=True,
        ),
        rx.recharts.bar(
            data_key="count",
            fill=styles.ACCENT,
            radius=[0, 3, 3, 0],
            max_bar_size=22,
            name="",
        ),
        rx.recharts.x_axis(
            type_="number",
            allow_decimals=False,
            tick=_TICK,
            axis_line=False,
            tick_line=False,
        ),
        rx.recharts.y_axis(
            data_key="label",
            type_="category",
            interval=0,
            width=112,
            tick=_TICK,
            axis_line=False,
            tick_line=False,
        ),
        _count_tooltip(),
        data=data,
        layout="vertical",
        bar_category_gap="18%",
        margin={"top": 4, "right": 16, "left": 4, "bottom": 0},
        height="100%",
        width="100%",
    )


def _kpi_group_label(text: str) -> rx.Component:
    return rx.text(
        text,
        size="1",
        weight="medium",
        style={
            "color": styles.TEXT_MUTED,
            "letterSpacing": "0.08em",
            "textTransform": "uppercase",
        },
    )


def _kpi_row(label: str, *cards) -> rx.Component:
    return rx.box(
        _kpi_group_label(label),
        rx.grid(
            *cards,
            columns=rx.breakpoints(initial="1", sm="2", lg="3"),
            spacing="3",
            width="100%",
            align="stretch",
            class_name="mt-3",
        ),
        width="100%",
    )


def _summary_panel(
    title: str,
    body: rx.Component,
    subtitle: str = "",
) -> rx.Component:
    return rx.box(
        _panel_heading(title, subtitle if subtitle else " "),
        rx.box(
            body,
            class_name="mt-4 flex min-h-[8.5rem] flex-1 items-center",
            width="100%",
        ),
        class_name="flex h-full min-w-0 flex-col overflow-hidden border px-6 py-5",
        style=styles.PANEL,
        width="100%",
        height="100%",
    )


def _status_column(title: str, value) -> rx.Component:
    return rx.box(
        rx.text(
            title,
            size="2",
            class_name="text-center",
            style={"color": styles.TEXT_SECONDARY},
        ),
        rx.heading(
            value,
            size="6",
            weight="medium",
            class_name="mt-2 text-center",
            style={"color": styles.TEXT_PRIMARY},
        ),
        class_name="min-w-0 flex-1",
    )


def _assignee_row(row: AssigneeRow) -> rx.Component:
    return rx.flex(
        rx.text(
            row["assignee"],
            size="2",
            class_name="w-[7.5rem] shrink-0 truncate",
            style={"color": styles.TEXT_PRIMARY},
        ),
        rx.box(
            rx.box(
                class_name="h-2 rounded-full",
                style={
                    "backgroundColor": styles.ACCENT,
                    "width": row["bar_pct"].to_string() + "%",
                    "minWidth": "0.25rem",
                },
            ),
            class_name="h-2 min-w-0 flex-1 overflow-hidden rounded-full",
            style={"backgroundColor": styles.BG_SECONDARY},
        ),
        rx.text(
            row["count"],
            size="2",
            weight="medium",
            class_name="w-6 shrink-0 text-right",
            style={"color": styles.TEXT_SECONDARY},
        ),
        align="center",
        gap="3",
        class_name="py-2",
        width="100%",
    )


def _oldest_row(row: OldestRow) -> rx.Component:
    return rx.flex(
        rx.box(
            rx.link(
                rx.text(
                    "#",
                    row["id"],
                    "  ",
                    row["title"],
                    size="2",
                    weight="medium",
                    class_name="break-words",
                ),
                href="/issues/" + row["id"].to_string(),
                underline="none",
                style=styles.LINK,
            ),
            rx.text(
                row["priority"],
                " · ",
                row["status"],
                size="1",
                class_name="mt-1",
                style={"color": styles.TEXT_MUTED},
            ),
            class_name="min-w-0",
        ),
        rx.text(
            row["age_days"],
            " days",
            size="2",
            class_name="shrink-0",
            style={"color": styles.TEXT_SECONDARY},
        ),
        justify="between",
        align="start",
        gap="3",
        wrap="wrap",
        class_name="border-b py-2.5 last:border-b-0",
        style={"borderColor": styles.BORDER},
        width="100%",
    )


def _active_row(row: ActiveIssueRow) -> rx.Component:
    return rx.flex(
        rx.link(
            rx.text(
                row["title"],
                size="2",
                class_name="break-words leading-snug",
            ),
            href="/issues/" + row["id"].to_string(),
            underline="none",
            class_name="min-w-0",
            style=styles.LINK,
        ),
        rx.text(
            row["activity_count"],
            size="2",
            weight="medium",
            class_name="shrink-0",
            style={"color": styles.TEXT_SECONDARY},
        ),
        justify="between",
        align="start",
        gap="4",
        class_name="border-b py-2 last:border-b-0",
        style={"borderColor": styles.BORDER},
        width="100%",
    )


def _priority_resolution_row(row) -> rx.Component:
    return rx.flex(
        rx.text(
            row["label"],
            size="2",
            style={"color": styles.TEXT_PRIMARY},
        ),
        rx.text(
            row["display"],
            size="2",
            style={"color": styles.TEXT_SECONDARY},
        ),
        justify="between",
        align="center",
        class_name="border-b py-3 last:border-b-0",
        style={"borderColor": styles.BORDER},
        width="100%",
    )


@rx.page(route="/analytics", title="Analytics", on_load=AppState.load_analytics_data)
@template
def analytics() -> rx.Component:
    """Operational analytics for the full issue database."""
    return rx.box(
        rx.heading(
            "Analytics",
            size="6",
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
                rx.vstack(
                    _kpi_row(
                        "Workload",
                        stat_card(
                            "Total Issues",
                            AppState.analytics_total_issues,
                            compact=True,
                        ),
                        stat_card(
                            "Open",
                            AppState.analytics_open_issues,
                            compact=True,
                        ),
                        stat_card(
                            "In Progress",
                            AppState.analytics_in_progress_issues,
                            compact=True,
                        ),
                    ),
                    _kpi_row(
                        "Resolution Performance",
                        stat_card(
                            "Resolved",
                            AppState.analytics_resolved_issues,
                            compact=True,
                        ),
                        stat_card(
                            "Avg Resolution Time",
                            AppState.analytics_avg_resolution_label,
                            compact=True,
                        ),
                        stat_card(
                            "Median Resolution Time",
                            AppState.analytics_median_resolution_label,
                            compact=True,
                        ),
                    ),
                    _kpi_row(
                        "Operational Health",
                        stat_card(
                            "Resolution Rate",
                            AppState.analytics_resolution_rate_label,
                            compact=True,
                        ),
                        stat_card(
                            "Critical Unresolved",
                            AppState.analytics_critical_unresolved,
                            subtitle=AppState.analytics_critical_unresolved_rate_label,
                            compact=True,
                        ),
                        stat_card(
                            "Reopened Issues",
                            AppState.analytics_reopened_issues,
                            compact=True,
                        ),
                    ),
                    spacing="5",
                    width="100%",
                    align="stretch",
                ),
                rx.grid(
                    _chart_panel(
                        _panel_heading(
                            "Issue Aging",
                            AppState.analytics_aging_insight,
                        ),
                        _chart_body(_vertical_bar_chart(AppState.issue_aging)),
                    ),
                    _list_panel(
                        _panel_heading(
                            "Oldest Unresolved Issues",
                            "Longest currently unresolved.",
                        ),
                        rx.cond(
                            AppState.oldest_unresolved.length() > 0,
                            rx.box(
                                rx.foreach(
                                    AppState.oldest_unresolved,
                                    _oldest_row,
                                ),
                                class_name="mt-3 flex min-h-0 flex-1 flex-col justify-center",
                            ),
                            rx.text(
                                "No unresolved issues.",
                                size="2",
                                class_name="mt-3",
                                style={"color": styles.TEXT_SECONDARY},
                            ),
                        ),
                    ),
                    columns=rx.breakpoints(initial="1", lg="2"),
                    spacing="4",
                    width="100%",
                    align="stretch",
                ),
                _full_panel(
                    _panel_title("Active Issues by Assignee"),
                    rx.cond(
                        AppState.assignee_workload.length() > 0,
                        rx.box(
                            rx.foreach(AppState.assignee_workload, _assignee_row),
                            class_name="mt-3",
                        ),
                        rx.text(
                            "No analytics data yet.",
                            size="2",
                            class_name="mt-3",
                            style={"color": styles.TEXT_SECONDARY},
                        ),
                    ),
                ),
                _full_panel(
                    _panel_title("Created vs Resolved Over Time"),
                    rx.cond(
                        AppState.created_vs_resolved.length() > 0,
                        rx.box(
                            rx.recharts.line_chart(
                                rx.recharts.cartesian_grid(
                                    stroke_dasharray="3 3",
                                    stroke=styles.CHART_GRID,
                                    vertical=False,
                                ),
                                rx.recharts.line(
                                    data_key="created",
                                    name="Created",
                                    type_="monotone",
                                    stroke=styles.ACCENT,
                                    stroke_width=2,
                                    dot=False,
                                ),
                                rx.recharts.line(
                                    data_key="resolved",
                                    name="Resolved",
                                    type_="monotone",
                                    stroke=styles.TEXT_SECONDARY,
                                    stroke_width=2,
                                    dot=False,
                                ),
                                rx.recharts.x_axis(
                                    data_key="period",
                                    interval=0,
                                    tick=_TICK,
                                    axis_line=False,
                                    tick_line=False,
                                ),
                                rx.recharts.y_axis(
                                    allow_decimals=False,
                                    tick=_TICK,
                                    axis_line=False,
                                    tick_line=False,
                                    width=28,
                                ),
                                rx.recharts.legend(
                                    vertical_align="top",
                                    height=28,
                                    icon_size=10,
                                ),
                                _trend_tooltip(),
                                data=AppState.created_vs_resolved,
                                margin={
                                    "top": 4,
                                    "right": 8,
                                    "left": 0,
                                    "bottom": 4,
                                },
                                height=_TREND_CHART_HEIGHT,
                                width="100%",
                            ),
                            class_name="mt-3 w-full min-w-0 overflow-hidden",
                            width="100%",
                        ),
                        rx.text(
                            "No analytics data yet.",
                            size="2",
                            class_name="mt-3",
                            style={"color": styles.TEXT_SECONDARY},
                        ),
                    ),
                ),
                _full_panel(
                    _panel_title("Resolution Performance"),
                    rx.grid(
                        rx.box(
                            rx.foreach(
                                AppState.resolution_by_priority_display,
                                _priority_resolution_row,
                            ),
                            class_name="flex h-full min-w-0 flex-col justify-center",
                        ),
                        rx.cond(
                            AppState.resolution_by_priority_chart.length() > 0,
                            rx.box(
                                rx.text(
                                    "Hours",
                                    size="1",
                                    class_name="mb-1 text-right",
                                    style={"color": styles.TEXT_MUTED},
                                ),
                                _vertical_bar_chart(
                                    AppState.resolution_by_priority_chart,
                                    data_key="hours",
                                    allow_decimals=True,
                                ),
                                class_name="min-h-0 w-full min-w-0",
                                style=_TREND_BODY_STYLE,
                                width="100%",
                                height="100%",
                            ),
                            rx.box(),
                        ),
                        columns=rx.breakpoints(initial="1", lg="2"),
                        spacing="4",
                        width="100%",
                        align="stretch",
                        class_name="mt-4",
                    ),
                ),
                rx.grid(
                    _chart_panel(
                        _panel_heading(
                            "Priority Distribution",
                            "Issues by priority.",
                        ),
                        _chart_body(
                            _vertical_bar_chart(AppState.priority_breakdown)
                        ),
                    ),
                    _chart_panel(
                        _panel_heading(
                            "Category Distribution",
                            "Issues by category.",
                        ),
                        _chart_body(
                            _horizontal_bar_chart(AppState.category_breakdown)
                        ),
                    ),
                    columns=rx.breakpoints(initial="1", lg="2"),
                    spacing="4",
                    width="100%",
                    align="stretch",
                ),
                rx.grid(
                    _summary_panel(
                        "Status Distribution",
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
                            gap="4",
                            width="100%",
                        ),
                    ),
                    _summary_panel(
                        "Activity",
                        rx.vstack(
                            rx.text(
                                "Status Changes",
                                size="2",
                                style={"color": styles.TEXT_SECONDARY},
                            ),
                            rx.heading(
                                AppState.analytics_status_changes,
                                size="6",
                                weight="medium",
                                style={"color": styles.TEXT_PRIMARY},
                            ),
                            rx.text(
                                "Recorded across issue history",
                                size="1",
                                class_name="mt-1",
                                style={"color": styles.TEXT_MUTED},
                            ),
                            spacing="1",
                            align="center",
                            width="100%",
                        ),
                    ),
                    _summary_panel(
                        "Most Active Issues",
                        rx.cond(
                            AppState.most_active_issues.length() > 0,
                            rx.box(
                                rx.foreach(
                                    AppState.most_active_issues,
                                    _active_row,
                                ),
                                width="100%",
                            ),
                            rx.text(
                                "No issue activity yet.",
                                size="2",
                                style={"color": styles.TEXT_SECONDARY},
                            ),
                        ),
                        subtitle="Top issues by recorded field changes",
                    ),
                    columns=rx.breakpoints(initial="1", lg="3"),
                    spacing="4",
                    width="100%",
                    align="stretch",
                ),
                spacing="8",
                width="100%",
                align="stretch",
                class_name="mt-6",
            ),
            rx.box(loading_indicator(), class_name="mt-6"),
        ),
    )
