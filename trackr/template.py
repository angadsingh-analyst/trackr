"""Shared page layout wrapping sidebar, navbar, and content."""

from collections.abc import Callable

import reflex as rx

from trackr import styles
from trackr.components.navbar import navbar
from trackr.components.sidebar import mobile_nav, sidebar


def template(page: Callable[[], rx.Component]):
    """Wrap page content in the application shell."""

    def wrapped() -> rx.Component:
        return rx.box(
            mobile_nav(),
            rx.flex(
                sidebar(),
                rx.box(
                    navbar(),
                    rx.box(
                        page(),
                        class_name="px-6 py-8 lg:px-10",
                    ),
                    class_name="min-w-0 flex-1",
                ),
                class_name="min-h-screen",
            ),
            class_name="min-h-screen",
            style={"backgroundColor": styles.BG_PAGE},
        )

    return wrapped
