"""About page for Trackr. Route stays /settings to avoid churn."""

import reflex as rx

from trackr import styles
from trackr.template import template

_HIGHLIGHTS = (
    "CRUD",
    "Audit trail",
    "Operational analytics",
    "Saved views",
    "CSV export",
    "Due dates & milestones",
)


def _section_label(text: str) -> rx.Component:
    return rx.text(
        text,
        size="1",
        weight="medium",
        style={"color": styles.TEXT_MUTED},
    )


@rx.page(route="/settings", title="About")
@template
def settings() -> rx.Component:
    """Concise About page for the portfolio build."""
    return rx.box(
        rx.heading(
            "About",
            size="6",
            weight="medium",
            style={"color": styles.TEXT_PRIMARY},
        ),
        rx.box(
            rx.heading(
                "Trackr",
                size="5",
                weight="medium",
                style={"color": styles.TEXT_PRIMARY},
            ),
            rx.text(
                "A lightweight issue-tracking and operational analytics application.",
                size="2",
                class_name="mt-2 max-w-xl leading-relaxed",
                style={"color": styles.TEXT_SECONDARY},
            ),
            class_name="mt-6",
        ),
        rx.grid(
            rx.box(
                rx.text(
                    "Trackr keeps issue work, status history, and operational "
                    "metrics in one place so a team can see what is open, what "
                    "is aging, and how work is resolving.",
                    size="2",
                    class_name="max-w-xl leading-relaxed",
                    style={"color": styles.TEXT_SECONDARY},
                ),
            ),
            rx.box(
                _section_label("Built with"),
                rx.text(
                    "Python · Reflex · SQLModel · PostgreSQL · Alembic",
                    size="2",
                    class_name="mt-2",
                    style={"color": styles.TEXT_PRIMARY},
                ),
                rx.text(
                    "Highlights",
                    size="1",
                    weight="medium",
                    class_name="mt-6",
                    style={"color": styles.TEXT_MUTED},
                ),
                rx.flex(
                    *[
                        rx.text(
                            item,
                            size="1",
                            class_name="rounded-md px-2.5 py-1",
                            style={
                                "color": styles.TEXT_SECONDARY,
                                "backgroundColor": styles.BG_SECONDARY,
                            },
                        )
                        for item in _HIGHLIGHTS
                    ],
                    wrap="wrap",
                    gap="2",
                    class_name="mt-2",
                ),
            ),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="6",
            width="100%",
            align="start",
            class_name="mt-6",
        ),
    )
