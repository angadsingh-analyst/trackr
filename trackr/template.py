"""Shared page layout wrapping sidebar, mobile navigation, and content."""

from collections.abc import Callable

import reflex as rx

from trackr import styles
from trackr.components.sidebar import mobile_nav, sidebar


def template(page: Callable[[], rx.Component]):
    """Wrap page content in the application shell."""

    def wrapped() -> rx.Component:
        return rx.box(
            mobile_nav(),
            rx.flex(
                sidebar(),
                rx.box(
                    rx.box(
                        page(),
                        class_name=f"{styles.CONTENT_X_PADDING} py-6",
                        style=styles.CONTENT_INNER,
                    ),
                    class_name="min-w-0 flex-1",
                ),
                class_name="min-h-screen",
            ),
            class_name="min-h-screen",
            style={"backgroundColor": styles.BG_PAGE},
        )

    return wrapped
