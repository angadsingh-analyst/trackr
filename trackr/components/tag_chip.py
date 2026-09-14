"""Neutral/accent Tag chips for list, board, detail, and selectors."""

import reflex as rx

from trackr import styles
from trackr.state import AppState, TagChip


def tag_chip(name) -> rx.Component:
    """Compact Tag label using accent styling only."""
    return rx.box(
        rx.text(name, size="1", weight="medium", class_name="truncate"),
        class_name="inline-flex max-w-full rounded-sm border px-2 py-0.5",
        style=styles.TAG_CHIP,
        title=name,
    )


def _compact_tag_chip(tag: TagChip) -> rx.Component:
    return tag_chip(tag["name"])


def compact_tag_chips(issue) -> rx.Component:
    """Two chips plus +N overflow, with accessible full-name metadata."""
    return rx.flex(
        rx.foreach(issue["visible_tags"], _compact_tag_chip),
        rx.cond(
            issue["tag_overflow"] > 0,
            rx.box(
                rx.text(
                    "+" + issue["tag_overflow"].to_string(),
                    size="1",
                    weight="medium",
                ),
                class_name="inline-flex rounded-sm border px-2 py-0.5",
                style=styles.TAG_OVERFLOW,
            ),
        ),
        wrap="wrap",
        align="center",
        gap="1",
        width="100%",
        class_name="mt-1",
        custom_attrs={
            "aria-label": rx.cond(
                issue["tag_names"] != "",
                "Tags: " + issue["tag_names"],
                "No tags",
            ),
        },
    )


def detail_tag_chips() -> rx.Component:
    """All tags for the issue detail page."""
    return rx.cond(
        AppState.detail_tags.length() > 0,
        rx.flex(
            rx.foreach(AppState.detail_tags, _compact_tag_chip),
            wrap="wrap",
            align="center",
            gap="1",
            width="100%",
            custom_attrs={"aria-label": "Tags"},
        ),
        rx.text("None", size="2", style={"color": styles.TEXT_MUTED}),
    )
