"""Dashboard page with summary statistics and placeholders."""

import reflex as rx

from trackr import styles
from trackr.components.badge import priority_badge, status_badge
from trackr.components.stat_card import stat_card
from trackr.state import AppState, IssueRow
from trackr.template import template


def _issue_row(issue: IssueRow) -> rx.Component:
    return rx.box(
        rx.flex(
            rx.box(
                rx.text(
                    issue["id"],
                    size="1",
                    weight="medium",
                    style={"color": styles.TEXT_MUTED},
                ),
                rx.text(
                    issue["title"],
                    size="2",
                    weight="medium",
                    class_name="mt-1",
                    style={"color": styles.TEXT_PRIMARY},
                ),
                class_name="min-w-0 flex-1",
            ),
            rx.vstack(
                status_badge(issue["status"]),
                priority_badge(issue["priority"]),
                rx.text(
                    issue["updated_at"],
                    size="1",
                    style={"color": styles.TEXT_MUTED},
                ),
                spacing="1",
                align="end",
                class_name="shrink-0 text-right",
            ),
            align="start",
            justify="between",
            gap="4",
            wrap="wrap",
        ),
        class_name="border-b px-5 py-4 last:border-b-0",
        style={"borderColor": styles.BORDER},
    )


@rx.page(route="/", title="Dashboard", on_load=AppState.load_dashboard_data)
@template
def dashboard() -> rx.Component:
    """Main dashboard with stats and placeholder sections."""
    return rx.vstack(
        rx.grid(
            stat_card("Open Issues", AppState.open_issues, "Currently unresolved"),
            stat_card("Critical Issues", AppState.critical_issues, "Needs attention"),
            stat_card("Resolved Issues", AppState.resolved_issues, "Marked resolved"),
            stat_card(
                "Resolution Rate",
                AppState.resolution_rate,
                "Resolved of all issues",
            ),
            columns=rx.breakpoints(initial="1", sm="2", lg="4"),
            spacing="4",
            width="100%",
        ),
        rx.grid(
            rx.box(
                rx.heading(
                    "Recent Issues",
                    size="4",
                    weight="medium",
                    class_name="px-5 py-4",
                    style={"color": styles.TEXT_PRIMARY},
                ),
                rx.cond(
                    AppState.recent_issues,
                    rx.foreach(AppState.recent_issues, _issue_row),
                    rx.box(
                        rx.text(
                            "No issues yet. Seed the database to see recent activity.",
                            size="2",
                            style={"color": styles.TEXT_SECONDARY},
                        ),
                        class_name="px-5 py-8",
                    ),
                ),
                class_name="overflow-hidden rounded-md border",
                style={
                    "backgroundColor": styles.BG_SURFACE,
                    "borderColor": styles.BORDER,
                },
            ),
            rx.box(
                rx.heading(
                    "Issue Analytics",
                    size="4",
                    weight="medium",
                    style={"color": styles.TEXT_PRIMARY},
                ),
                rx.text(
                    "See totals, distributions, and assignee workload "
                    "across every issue.",
                    size="2",
                    class_name="mt-4 max-w-md leading-relaxed",
                    style={"color": styles.TEXT_SECONDARY},
                ),
                rx.link(
                    "View full analytics →",
                    href="/analytics",
                    class_name="mt-6 inline-block",
                    style={"color": styles.TEXT_PRIMARY},
                ),
                class_name="rounded-md border p-6",
                style={
                    "backgroundColor": styles.BG_SURFACE,
                    "borderColor": styles.BORDER,
                },
            ),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
            class_name="mt-8",
        ),
        spacing="0",
        width="100%",
        align="stretch",
    )
