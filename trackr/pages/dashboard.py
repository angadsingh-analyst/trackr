"""Operational dashboard: KPIs, attention, recent work, and a compact trend."""

import reflex as rx

from trackr import styles
from trackr.activity import DashboardActivityRow
from trackr.analytics import OldestRow
from trackr.components.badge import priority_badge, status_badge
from trackr.components.loading import loading_indicator
from trackr.components.stat_card import stat_card
from trackr.state import AppState, IssueRow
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


def _attention_row(row: OldestRow) -> rx.Component:
    return rx.box(
        rx.flex(
            rx.box(
                rx.text(
                    "#",
                    row["id"],
                    size="1",
                    weight="medium",
                    style={"color": styles.TEXT_MUTED},
                ),
                rx.link(
                    rx.text(
                        row["title"],
                        size="2",
                        weight="medium",
                    ),
                    href="/issues/" + row["id"].to_string(),
                    underline="none",
                    style=styles.LINK,
                ),
                rx.flex(
                    priority_badge(row["priority"]),
                    status_badge(row["status"]),
                    gap="2",
                    class_name="mt-2",
                    wrap="wrap",
                ),
            ),
            rx.text(
                row["age_days"],
                " days old",
                size="1",
                style={"color": styles.TEXT_MUTED},
            ),
            justify="between",
            align="start",
            gap="4",
            wrap="wrap",
            width="100%",
        ),
        class_name="border-b py-4 last:border-b-0",
        style={
            "borderColor": styles.BORDER,
            **styles.LIST_ROW_HOVER,
        },
    )


def _recent_issue_row(issue: IssueRow) -> rx.Component:
    return rx.box(
        rx.flex(
            rx.box(
                rx.text(
                    "#",
                    issue["id"],
                    size="1",
                    weight="medium",
                    style={"color": styles.TEXT_MUTED},
                ),
                rx.link(
                    rx.text(
                        issue["title"],
                        size="2",
                        weight="medium",
                    ),
                    href="/issues/" + issue["id"].to_string(),
                    underline="none",
                    style=styles.LINK,
                ),
                rx.text(
                    issue["created_at"],
                    size="1",
                    class_name="mt-1",
                    style={"color": styles.TEXT_MUTED},
                ),
            ),
            rx.vstack(
                status_badge(issue["status"]),
                priority_badge(issue["priority"]),
                spacing="1",
                align="end",
            ),
            justify="between",
            align="start",
            gap="4",
            wrap="wrap",
            width="100%",
        ),
        class_name="border-b py-4 last:border-b-0",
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
                size="2",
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
        class_name="border-b py-4 last:border-b-0",
        style={
            "borderColor": styles.BORDER,
            **styles.LIST_ROW_HOVER,
        },
    )


@rx.page(route="/", title="Dashboard", on_load=AppState.load_dashboard_data)
@template
def dashboard() -> rx.Component:
    """Operational overview of open work, risk, and recent change."""
    return rx.vstack(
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
                        "Average Resolution Time",
                        AppState.dashboard_avg_resolution_label,
                        accent=styles.ACCENT,
                    ),
                    columns=rx.breakpoints(initial="1", sm="2", lg="3"),
                    spacing="4",
                    width="100%",
                ),
                _panel(
                    _panel_title("Needs Attention"),
                    rx.cond(
                        AppState.needs_attention.length() > 0,
                        rx.box(
                            rx.foreach(AppState.needs_attention, _attention_row),
                            class_name="mt-2",
                        ),
                        rx.text(
                            "Nothing needs attention.",
                            size="2",
                            class_name="mt-4",
                            style={"color": styles.TEXT_SECONDARY},
                        ),
                    ),
                ),
                rx.grid(
                    _panel(
                        _panel_title("Recent Issues"),
                        rx.cond(
                            AppState.recent_issues.length() > 0,
                            rx.box(
                                rx.foreach(AppState.recent_issues, _recent_issue_row),
                                class_name="mt-2",
                            ),
                            rx.text(
                                "No issues yet.",
                                size="2",
                                class_name="mt-4",
                                style={"color": styles.TEXT_SECONDARY},
                            ),
                        ),
                    ),
                    _panel(
                        _panel_title("Recent Activity"),
                        rx.cond(
                            AppState.dashboard_recent_activity.length() > 0,
                            rx.box(
                                rx.foreach(
                                    AppState.dashboard_recent_activity,
                                    _activity_row,
                                ),
                                class_name="mt-2",
                            ),
                            rx.text(
                                "No activity recorded yet.",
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
                    _panel_title("Created vs Resolved"),
                    rx.cond(
                        AppState.dashboard_created_vs_resolved.length() > 0,
                        rx.recharts.line_chart(
                            rx.recharts.cartesian_grid(
                                stroke_dasharray="3 3",
                                stroke=styles.BORDER,
                            ),
                            rx.recharts.line(
                                data_key="created",
                                name="Created",
                                type_="monotone",
                                stroke=styles.ACCENT,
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
                            data=AppState.dashboard_created_vs_resolved,
                            height=200,
                            width="100%",
                        ),
                        rx.text(
                            "No trend data yet.",
                            size="2",
                            class_name="mt-4",
                            style={"color": styles.TEXT_SECONDARY},
                        ),
                    ),
                    rx.link(
                        "View full analytics →",
                        href="/analytics",
                        class_name="mt-4 inline-block",
                        style=styles.LINK,
                    ),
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
