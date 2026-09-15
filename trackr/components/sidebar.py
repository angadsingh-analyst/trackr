"""Left sidebar navigation."""

import reflex as rx

from trackr import styles
from trackr.state import AppState

NAV_ITEMS = [
    {"label": "Dashboard", "href": "/"},
    {"label": "Issues", "href": "/issues"},
    {"label": "Milestones", "href": "/milestones"},
    {"label": "Analytics", "href": "/analytics"},
    {"label": "About", "href": "/settings"},
]


def _is_active(href: str):
    return rx.cond(
        href == "/issues",
        (AppState.router.route_id == "/issues")
        | (AppState.router.route_id == "/issues/[issue_id]"),
        rx.cond(
            href == "/milestones",
            (AppState.router.route_id == "/milestones")
            | (AppState.router.route_id == "/milestones/[milestone_id]"),
            AppState.router.url.path == href,
        ),
    )


def _nav_link(label: str, href: str) -> rx.Component:
    is_active = _is_active(href)
    return rx.link(
        rx.box(
            rx.text(
                label,
                size="2",
                weight=rx.cond(is_active, "medium", "regular"),
            ),
            class_name="rounded-md px-3 py-2",
            style={
                "backgroundColor": rx.cond(
                    is_active,
                    styles.ACCENT_TINT,
                    "transparent",
                ),
                "color": rx.cond(
                    is_active,
                    styles.ACCENT,
                    styles.TEXT_SECONDARY,
                ),
                "transition": styles.TRANSITION,
                "_hover": {
                    "backgroundColor": rx.cond(
                        is_active,
                        styles.ACCENT_TINT,
                        styles.BG_SECONDARY,
                    ),
                    "color": rx.cond(
                        is_active,
                        styles.ACCENT,
                        styles.TEXT_PRIMARY,
                    ),
                },
            },
        ),
        href=href,
        underline="none",
        width="100%",
        style={"_focus_visible": styles.FOCUS_VISIBLE},
    )


def _mobile_link(label: str, href: str) -> rx.Component:
    is_active = _is_active(href)
    return rx.link(
        rx.text(
            label,
            size="2",
            weight=rx.cond(is_active, "medium", "regular"),
        ),
        href=href,
        underline="none",
        class_name="rounded-md px-2 py-2",
        style={
            "color": rx.cond(is_active, styles.ACCENT, styles.TEXT_SECONDARY),
            "backgroundColor": rx.cond(is_active, styles.ACCENT_TINT, "transparent"),
            "transition": styles.TRANSITION,
            "_hover": {"color": styles.ACCENT_HOVER},
            "_focus_visible": styles.FOCUS_VISIBLE,
        },
    )


def sidebar() -> rx.Component:
    """Desktop sidebar with app branding and navigation."""
    return rx.box(
        rx.vstack(
            rx.box(
                rx.heading(
                    "Trackr",
                    size="5",
                    weight="bold",
                    style={"color": styles.TEXT_PRIMARY},
                ),
                rx.text(
                    "Issue tracking",
                    size="1",
                    class_name="mt-1",
                    style={"color": styles.TEXT_MUTED},
                ),
                class_name="px-4 py-5",
            ),
            rx.vstack(
                *[_nav_link(item["label"], item["href"]) for item in NAV_ITEMS],
                spacing="1",
                width="100%",
                class_name="px-3",
            ),
            spacing="0",
            align="start",
            width="100%",
            height="100%",
        ),
        class_name="hidden shrink-0 border-r lg:flex lg:flex-col",
        style={
            "width": styles.SIDEBAR_WIDTH,
            "backgroundColor": styles.BG_SURFACE,
            "borderColor": styles.BORDER,
            "minHeight": "100vh",
        },
    )


def mobile_nav() -> rx.Component:
    """Compact horizontal navigation for smaller screens."""
    return rx.box(
        rx.hstack(
            rx.heading(
                "Trackr",
                size="4",
                weight="bold",
                style={"color": styles.TEXT_PRIMARY},
            ),
            rx.spacer(),
            rx.hstack(
                *[_mobile_link(item["label"], item["href"]) for item in NAV_ITEMS],
                spacing="2",
                wrap="wrap",
                justify="end",
            ),
            width="100%",
            align="center",
        ),
        class_name="border-b px-4 py-3 lg:hidden",
        style={
            "backgroundColor": styles.BG_SURFACE,
            "borderColor": styles.BORDER,
        },
    )
