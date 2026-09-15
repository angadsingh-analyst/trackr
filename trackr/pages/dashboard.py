"""Operational dashboard: KPIs, attention, recent work, and a compact trend."""

import reflex as rx
from reflex.vars.function import FunctionStringVar

from trackr import styles
from trackr.activity import DashboardActivityRow
from trackr.analytics import OldestRow
from trackr.components.badge import priority_badge, status_badge
from trackr.components.loading import loading_indicator
from trackr.components.stat_card import stat_card
from trackr.issues_filters import PULSE_CRITICAL_PATH, PULSE_UNRESOLVED_PATH
from trackr.state import AppState, IssueRow
from trackr.template import template

_DONUT_HEIGHT = 240
_ISSUE_COUNT_FORMATTER = FunctionStringVar.create(
    "((value) => { const n = Number(value); "
    "return [n === 1 ? '1 issue' : `${n} issues`, '']; })"
)


def _panel(*children) -> rx.Component:
    return rx.box(
        *children,
        class_name="min-w-0 overflow-hidden border px-6 py-5",
        style=styles.PANEL,
        width="100%",
    )


def _peer_panel(*children) -> rx.Component:
    return rx.box(
        *children,
        class_name="flex h-full min-w-0 flex-col overflow-hidden border px-6 py-5",
        style=styles.PANEL,
        width="100%",
        height="100%",
    )


def _pulse_metric(value, label: str, href: str, aria_label, on_click=None) -> rx.Component:
    return rx.link(
        rx.hstack(
            rx.text(
                value,
                as_="span",
                size="2",
                class_name="trackr-pulse-metric-value",
            ),
            rx.text(
                label,
                as_="span",
                size="2",
                class_name="trackr-pulse-metric-label",
            ),
            spacing="2",
            align="baseline",
            class_name="trackr-pulse-metric",
        ),
        href=href,
        on_click=on_click,
        underline="none",
        aria_label=aria_label,
        class_name="trackr-pulse-metric-link",
    )


def _trackr_pulse() -> rx.Component:
    return rx.box(
        rx.el.style(styles.PULSE_DOT_CSS + styles.PULSE_METRIC_CSS),
        rx.flex(
            rx.flex(
                rx.box(
                    class_name="trackr-pulse-dot h-2 w-2 shrink-0 rounded-full",
                ),
                rx.text(
                    "Trackr Pulse",
                    size="1",
                    weight="medium",
                    class_name="trackr-pulse-title",
                    style={
                        "letterSpacing": "0.08em",
                        "textTransform": "uppercase",
                    },
                ),
                align="center",
                gap="2",
            ),
            rx.text(
                AppState.dashboard_pulse_state,
                size="1",
                weight="medium",
                style={"color": styles.TEXT_SECONDARY},
            ),
            justify="between",
            align="center",
            gap="3",
            wrap="wrap",
            width="100%",
        ),
        rx.cond(
            AppState.dashboard_total_issues <= 0,
            rx.text(
                "No issues yet.",
                size="2",
                class_name="mt-1.5",
                style={"color": styles.TEXT_SECONDARY},
            ),
            rx.cond(
                AppState.dashboard_unresolved_count <= 0,
                rx.text(
                    "All tracked issues are resolved.",
                    size="2",
                    class_name="mt-1.5",
                    style={"color": styles.TEXT_SECONDARY},
                ),
                rx.box(
                    _pulse_metric(
                        AppState.dashboard_unresolved_count,
                        "unresolved",
                        PULSE_UNRESOLVED_PATH,
                        AppState.pulse_unresolved_aria,
                    ),
                    _pulse_metric(
                        AppState.dashboard_critical_unresolved,
                        "critical",
                        PULSE_CRITICAL_PATH,
                        AppState.pulse_critical_aria,
                    ),
                    _pulse_metric(
                        AppState.dashboard_oldest_unresolved_label,
                        "oldest",
                        "/analytics",
                        "View oldest unresolved issue",
                    ),
                    _pulse_metric(
                        AppState.dashboard_reopened_count,
                        "reopened",
                        "/analytics",
                        "View reopened issue analytics",
                    ),
                    class_name="trackr-pulse-metrics mt-1.5",
                ),
            ),
        ),
        class_name=AppState.dashboard_pulse_card_class,
        style={
            "borderColor": styles.BORDER,
            "borderRadius": styles.RADIUS_PANEL,
        },
        width="100%",
    )


def _planning_fact(label: str, value, href: str | None = None) -> rx.Component:
    body = rx.box(
        rx.text(label, size="1", style={"color": styles.TEXT_MUTED}),
        rx.text(
            value,
            size="2",
            weight="medium",
            class_name="mt-1",
            style={"color": styles.TEXT_PRIMARY},
        ),
        class_name="min-w-0",
    )
    if href is None:
        return body
    return rx.link(body, href=href, underline="none", style=styles.LINK)


def _planning_snapshot() -> rx.Component:
    return rx.box(
        rx.text(
            "Planning",
            size="1",
            weight="medium",
            style={
                "color": styles.TEXT_MUTED,
                "letterSpacing": "0.08em",
                "textTransform": "uppercase",
            },
        ),
        rx.grid(
            _planning_fact("Overdue", AppState.dashboard_overdue_count),
            _planning_fact("Due in next 7 days", AppState.dashboard_due_soon_count),
            rx.cond(
                AppState.dashboard_next_milestone_id > 0,
                rx.box(
                    rx.text(
                        "Next milestone",
                        size="1",
                        style={"color": styles.TEXT_MUTED},
                    ),
                    rx.link(
                        AppState.dashboard_next_milestone_name,
                        href="/milestones/"
                        + AppState.dashboard_next_milestone_id.to_string(),
                        size="2",
                        weight="medium",
                        class_name="mt-1",
                        underline="none",
                        style=styles.LINK,
                    ),
                    rx.cond(
                        AppState.dashboard_next_milestone_due != "",
                        rx.text(
                            AppState.dashboard_next_milestone_due,
                            size="1",
                            class_name="mt-1",
                            style={"color": styles.TEXT_MUTED},
                        ),
                    ),
                    class_name="min-w-0",
                ),
                _planning_fact("Next milestone", "None"),
            ),
            columns=rx.breakpoints(initial="1", sm="3"),
            spacing="4",
            width="100%",
            class_name="mt-3",
        ),
        class_name="border px-6 py-5",
        style=styles.PANEL,
        width="100%",
    )


def _panel_title(text: str) -> rx.Component:
    return rx.heading(
        text,
        size="3",
        weight="medium",
        style={"color": styles.TEXT_PRIMARY},
    )


def _section_label(text: str) -> rx.Component:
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


def _status_legend_row(name: str, value, color: str) -> rx.Component:
    return rx.flex(
        rx.box(
            class_name="mt-1.5 h-2 w-2 shrink-0 rounded-full",
            style={"backgroundColor": color},
        ),
        rx.text(
            name,
            size="2",
            class_name="min-w-0 flex-1",
            style={"color": styles.TEXT_PRIMARY},
        ),
        rx.text(
            value,
            size="2",
            weight="medium",
            class_name="shrink-0",
            style={"color": styles.TEXT_SECONDARY},
        ),
        align="center",
        gap="3",
        width="100%",
    )


def _status_mix_legend() -> rx.Component:
    return rx.vstack(
        _status_legend_row(
            "Open",
            AppState.dashboard_open_count,
            styles.STATUS_OPEN_FG,
        ),
        _status_legend_row(
            "In Progress",
            AppState.dashboard_in_progress,
            styles.STATUS_IN_PROGRESS_FG,
        ),
        _status_legend_row(
            "Resolved",
            AppState.dashboard_resolved_count,
            styles.STATUS_RESOLVED_FG,
        ),
        spacing="4",
        width="100%",
        justify="center",
        class_name="min-w-0 flex-1",
    )


def _status_mix_donut() -> rx.Component:
    return rx.box(
        rx.recharts.pie_chart(
            rx.recharts.pie(
                rx.recharts.cell(fill=styles.STATUS_OPEN_FG),
                rx.recharts.cell(fill=styles.STATUS_IN_PROGRESS_FG),
                rx.recharts.cell(fill=styles.STATUS_RESOLVED_FG),
                data=AppState.dashboard_status_mix,
                data_key="value",
                name_key="name",
                inner_radius="58%",
                outer_radius="80%",
                padding_angle=2,
                stroke=styles.BG_SURFACE,
                is_animation_active=False,
            ),
            rx.recharts.graphing_tooltip(
                cursor=False,
                separator="",
                is_animation_active=False,
                content_style=styles.CHART_TOOLTIP_CONTENT,
                label_style=styles.CHART_TOOLTIP_LABEL,
                item_style=styles.CHART_TOOLTIP_ITEM,
                custom_attrs={"formatter": _ISSUE_COUNT_FORMATTER},
            ),
            data=AppState.dashboard_status_mix,
            margin={"top": 0, "right": 0, "left": 0, "bottom": 0},
            height=_DONUT_HEIGHT,
            width="100%",
        ),
        rx.box(
            rx.heading(
                AppState.dashboard_total_issues,
                size="6",
                weight="medium",
                style={"color": styles.TEXT_PRIMARY},
            ),
            rx.text(
                "issues",
                size="1",
                style={"color": styles.TEXT_MUTED},
            ),
            class_name="pointer-events-none absolute inset-0 flex flex-col items-center justify-center",
        ),
        class_name="relative mx-auto w-full max-w-[240px] shrink-0",
        width="100%",
    )


def _priority_fill(label):
    return rx.cond(
        label == "Critical",
        styles.PRIORITY_CRITICAL_FG,
        rx.cond(
            label == "High",
            styles.PRIORITY_HIGH_FG,
            rx.cond(
                label == "Medium",
                styles.PRIORITY_MEDIUM_FG,
                styles.PRIORITY_LOW_FG,
            ),
        ),
    )


def _priority_pressure_row(row: dict) -> rx.Component:
    return rx.flex(
        rx.text(
            row["label"],
            size="2",
            class_name="w-[5.5rem] shrink-0",
            style={"color": styles.TEXT_PRIMARY},
        ),
        rx.box(
            rx.box(
                class_name="h-2 rounded-full",
                style={
                    "backgroundColor": _priority_fill(row["label"]),
                    "width": row["bar_pct"].to_string() + "%",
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
        width="100%",
    )


def _attention_row(row: OldestRow) -> rx.Component:
    return rx.box(
        rx.flex(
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
                class_name="min-w-0",
                style=styles.LINK,
            ),
            rx.text(
                row["age_days"],
                " days",
                size="1",
                class_name="shrink-0",
                style={"color": styles.TEXT_MUTED},
            ),
            justify="between",
            align="start",
            gap="3",
            wrap="wrap",
            width="100%",
        ),
        rx.flex(
            priority_badge(row["priority"]),
            status_badge(row["status"]),
            gap="2",
            class_name="mt-1.5",
            wrap="wrap",
            align="center",
        ),
        rx.box(
            rx.box(
                class_name="h-1 rounded-full",
                style={
                    "backgroundColor": styles.ACCENT,
                    "width": row["age_bar_pct"].to_string() + "%",
                    "minWidth": "4%",
                },
            ),
            class_name="mt-2 w-full overflow-hidden rounded-full",
            style={"backgroundColor": styles.BG_SECONDARY},
        ),
        class_name="border-b py-3 last:border-b-0",
        style={
            "borderColor": styles.BORDER,
            **styles.LIST_ROW_HOVER,
        },
    )


def _recent_issue_row(issue: IssueRow) -> rx.Component:
    return rx.box(
        rx.flex(
            rx.box(
                rx.link(
                    rx.text(
                        issue["title"],
                        size="2",
                        weight="medium",
                        class_name="break-words",
                    ),
                    href="/issues/" + issue["id"].to_string(),
                    underline="none",
                    style=styles.LINK,
                ),
                rx.text(
                    "#",
                    issue["id"],
                    "  ·  ",
                    issue["created_at"],
                    size="1",
                    class_name="mt-1",
                    style={"color": styles.TEXT_MUTED},
                ),
                class_name="min-w-0",
            ),
            rx.hstack(
                status_badge(issue["status"]),
                priority_badge(issue["priority"]),
                spacing="2",
                wrap="wrap",
            ),
            justify="between",
            align="start",
            gap="3",
            wrap="wrap",
            width="100%",
        ),
        class_name="border-b py-3 last:border-b-0",
        style={
            "borderColor": styles.BORDER,
            **styles.LIST_ROW_HOVER,
        },
    )


def _activity_row(row: DashboardActivityRow) -> rx.Component:
    return rx.box(
        rx.text(
            row["summary"],
            size="2",
            weight="medium",
            style={"color": styles.TEXT_PRIMARY},
        ),
        rx.link(
            rx.text(
                "#",
                row["issue_id"],
                "  ",
                row["issue_title"],
                size="1",
                class_name="break-words",
            ),
            href="/issues/" + row["issue_id"].to_string(),
            underline="none",
            style=styles.LINK,
        ),
        rx.cond(
            row["show_values"],
            rx.text(
                row["old_value"],
                " → ",
                row["new_value"],
                size="1",
                class_name="mt-1",
                style={"color": styles.TEXT_SECONDARY},
            ),
        ),
        rx.text(
            row["created_at"],
            size="1",
            class_name="mt-1",
            style={"color": styles.TEXT_MUTED},
        ),
        class_name="border-b py-3 last:border-b-0",
        style={
            "borderColor": styles.BORDER,
            **styles.LIST_ROW_HOVER,
        },
    )


@rx.page(route="/", title="Dashboard", on_load=AppState.load_dashboard_data)
@template
def dashboard() -> rx.Component:
    """Operational overview of open work, risk, and recent change."""
    return rx.box(
        rx.heading(
            "Dashboard",
            size="6",
            weight="medium",
            style={"color": styles.TEXT_PRIMARY},
        ),
        rx.text(
            "What needs attention, and how work is moving.",
            size="2",
            class_name="mt-2",
            style={"color": styles.TEXT_SECONDARY},
        ),
        rx.cond(
            AppState.dashboard_loaded,
            rx.vstack(
                _trackr_pulse(),
                _planning_snapshot(),
                rx.grid(
                    stat_card(
                        "Open Issues",
                        AppState.open_issues,
                        accent=styles.STATUS_OPEN_FG,
                    ),
                    stat_card(
                        "Critical Unresolved",
                        AppState.dashboard_critical_unresolved,
                        accent=styles.PRIORITY_CRITICAL_FG,
                    ),
                    stat_card(
                        "In Progress",
                        AppState.dashboard_in_progress,
                        accent=styles.STATUS_IN_PROGRESS_FG,
                    ),
                    stat_card(
                        "Resolution Rate",
                        AppState.resolution_rate,
                        accent=styles.STATUS_RESOLVED_FG,
                    ),
                    stat_card(
                        "Avg Resolution Time",
                        AppState.dashboard_avg_resolution_label,
                        accent=styles.ACCENT,
                    ),
                    columns=rx.breakpoints(initial="1", sm="2", md="3", lg="5"),
                    spacing="3",
                    width="100%",
                    align="stretch",
                ),
                rx.box(
                    rx.flex(
                        _section_label("Workload Snapshot"),
                        rx.link(
                            "Explore analytics →",
                            href="/analytics",
                            style=styles.LINK,
                        ),
                        justify="between",
                        align="center",
                        gap="3",
                        wrap="wrap",
                        width="100%",
                    ),
                    rx.grid(
                        _peer_panel(
                            _panel_title("Status Mix"),
                            rx.text(
                                "Current issue lifecycle.",
                                size="1",
                                class_name="mt-1",
                                style={"color": styles.TEXT_MUTED},
                            ),
                            rx.flex(
                                rx.cond(
                                    AppState.dashboard_total_issues > 0,
                                    _status_mix_donut(),
                                    rx.box(
                                        rx.text(
                                            "No issues yet.",
                                            size="2",
                                            style={"color": styles.TEXT_SECONDARY},
                                        ),
                                        class_name="flex h-[240px] w-full max-w-[240px] shrink-0 items-center justify-center",
                                    ),
                                ),
                                _status_mix_legend(),
                                direction=rx.breakpoints(
                                    initial="column",
                                    md="row",
                                ),
                                align="center",
                                gap="5",
                                class_name="mt-4 min-h-0 flex-1",
                                width="100%",
                            ),
                        ),
                        _peer_panel(
                            _panel_title("Priority Pressure"),
                            rx.text(
                                "Unresolved issues by priority.",
                                size="1",
                                class_name="mt-1",
                                style={"color": styles.TEXT_MUTED},
                            ),
                            rx.vstack(
                                rx.foreach(
                                    AppState.dashboard_unresolved_priority,
                                    _priority_pressure_row,
                                ),
                                spacing="4",
                                width="100%",
                                class_name="mt-4 min-h-0 flex-1 justify-center",
                            ),
                            rx.text(
                                AppState.dashboard_critical_takeaway,
                                size="1",
                                class_name="mt-4",
                                style={"color": styles.TEXT_SECONDARY},
                            ),
                        ),
                        columns=rx.breakpoints(initial="1", lg="2"),
                        spacing="4",
                        width="100%",
                        align="stretch",
                        class_name="mt-3",
                    ),
                    width="100%",
                ),
                _panel(
                    _panel_title("Needs Attention"),
                    rx.cond(
                        AppState.needs_attention.length() > 0,
                        rx.box(
                            rx.foreach(AppState.needs_attention, _attention_row),
                            class_name="mt-3",
                        ),
                        rx.text(
                            "Nothing needs attention.",
                            size="2",
                            class_name="mt-3",
                            style={"color": styles.TEXT_SECONDARY},
                        ),
                    ),
                ),
                rx.grid(
                    _peer_panel(
                        _panel_title("Recent Issues"),
                        rx.cond(
                            AppState.recent_issues.length() > 0,
                            rx.box(
                                rx.foreach(AppState.recent_issues, _recent_issue_row),
                                class_name="mt-3 min-h-0 flex-1",
                            ),
                            rx.text(
                                "No issues yet.",
                                size="2",
                                class_name="mt-3",
                                style={"color": styles.TEXT_SECONDARY},
                            ),
                        ),
                    ),
                    _peer_panel(
                        _panel_title("Recent Activity"),
                        rx.cond(
                            AppState.dashboard_recent_activity.length() > 0,
                            rx.box(
                                rx.foreach(
                                    AppState.dashboard_recent_activity,
                                    _activity_row,
                                ),
                                class_name="mt-3 min-h-0 flex-1",
                            ),
                            rx.text(
                                "No activity recorded yet.",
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
                _panel(
                    _panel_title("Created vs Resolved"),
                    rx.cond(
                        AppState.dashboard_momentum_lead != "",
                        rx.flex(
                            rx.text(
                                AppState.dashboard_momentum_lead,
                                size="1",
                                style={"color": styles.TEXT_SECONDARY},
                            ),
                            rx.text(
                                AppState.dashboard_momentum_net,
                                size="1",
                                weight="medium",
                                style={"color": styles.TEXT_PRIMARY},
                            ),
                            wrap="wrap",
                            class_name="mt-1",
                            width="100%",
                        ),
                    ),
                    rx.cond(
                        AppState.dashboard_created_vs_resolved.length() > 0,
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
                                    interval="preserveStartEnd",
                                    tick={"fontSize": 11, "fill": styles.CHART_TICK},
                                    axis_line=False,
                                    tick_line=False,
                                ),
                                rx.recharts.y_axis(
                                    allow_decimals=False,
                                    tick={"fontSize": 11, "fill": styles.CHART_TICK},
                                    axis_line=False,
                                    tick_line=False,
                                    width=32,
                                ),
                                rx.recharts.legend(),
                                rx.recharts.graphing_tooltip(
                                    cursor={
                                        "stroke": styles.BORDER,
                                        "fill": "transparent",
                                    },
                                    is_animation_active=False,
                                    content_style=styles.CHART_TOOLTIP_CONTENT,
                                    label_style=styles.CHART_TOOLTIP_LABEL,
                                    item_style=styles.CHART_TOOLTIP_ITEM,
                                ),
                                data=AppState.dashboard_created_vs_resolved,
                                margin={"top": 8, "right": 8, "left": 0, "bottom": 0},
                                height=200,
                                width="100%",
                            ),
                            class_name="mt-3 w-full min-w-0 overflow-hidden",
                            width="100%",
                        ),
                        rx.text(
                            "No trend data yet.",
                            size="2",
                            class_name="mt-3",
                            style={"color": styles.TEXT_SECONDARY},
                        ),
                    ),
                ),
                spacing="6",
                width="100%",
                align="stretch",
                class_name="mt-6",
            ),
            rx.box(loading_indicator(), class_name="mt-6"),
        ),
    )
