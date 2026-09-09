"""Left sidebar navigation."""

import reflex as rx

from trackr import styles
from trackr.state import AppState

NAV_ITEMS = [
    {"label": "Dashboard", "href": "/"},
    {"label": "Issues", "href": "/issues"},
    {"label": "Analytics", "href": "/analytics"},
    {"label": "Settings", "href": "/settings"},
]


def _nav_link(label: str, href: str) -> rx.Component:
    is_active = rx.cond(
        href == "/issues",
        (AppState.router.route_id == "/issues")
        | (AppState.router.route_id == "/issues/[issue_id]"),
        AppState.router.url.path == href,
    )
    return rx.link(
        rx.box(
            rx.text(
                label,
                size="2",
                weight=rx.cond(is_active, "medium", "regular"),
            ),
            class_name="rounded-md px-3 py-2 transition-colors",
            style={
                "backgroundColor": rx.cond(
                    is_active,
                    "#F3F4F6",
                    "transparent",
                ),
                "color": rx.cond(
                    is_active,
                    styles.TEXT_PRIMARY,
                    styles.TEXT_SECONDARY,
                ),
            },
        ),
        href=href,
        underline="none",
        width="100%",
    )


def sidebar() -> rx.Component:
    """Desktop sidebar with app branding and navigation."""
    return rx.box(
        rx.vstack(
            rx.box(
                rx.heading(
                    "Trackr",
                    size="5",
                    weight="medium",
                    style={"color": styles.TEXT_PRIMARY},
                ),
                rx.text(
                    "Issue tracking",
                    size="1",
                    class_name="mt-1",
                    style={"color": styles.TEXT_MUTED},
                ),
                class_name="px-4 py-6",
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
                weight="medium",
                style={"color": styles.TEXT_PRIMARY},
            ),
            rx.spacer(),
            rx.hstack(
                *[
                    rx.link(
                        rx.text(item["label"], size="1"),
                        href=item["href"],
                        underline="none",
                        style={"color": styles.TEXT_SECONDARY},
                    )
                    for item in NAV_ITEMS
                ],
                spacing="4",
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
