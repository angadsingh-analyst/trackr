"""Create/Edit Tag selector using Reflex primitives and AppState IDs."""

import reflex as rx

from trackr import styles
from trackr.components.tag_chip import tag_chip
from trackr.constants import MAX_TAGS_PER_ISSUE, TAG_MAX_LENGTH, TAG_SELECT_PLACEHOLDER
from trackr.state import AppState, TagChip


def _remove_create_tag(tag: TagChip) -> rx.Component:
    return rx.hstack(
        tag_chip(tag["name"]),
        rx.button(
            "×",
            type="button",
            variant="ghost",
            size="1",
            on_click=AppState.remove_create_tag(tag["id"]),
            custom_attrs={"aria-label": "Remove tag " + tag["name"]},
            style=styles.GHOST_BUTTON,
        ),
        spacing="1",
        align="center",
        class_name="min-w-0",
    )


def _remove_edit_tag(tag: TagChip) -> rx.Component:
    return rx.hstack(
        tag_chip(tag["name"]),
        rx.button(
            "×",
            type="button",
            variant="ghost",
            size="1",
            on_click=AppState.remove_edit_tag(tag["id"]),
            custom_attrs={"aria-label": "Remove tag " + tag["name"]},
            style=styles.GHOST_BUTTON,
        ),
        spacing="1",
        align="center",
        class_name="min-w-0",
    )


def _label(text: str) -> rx.Component:
    return rx.text(
        text,
        size="2",
        weight="medium",
        style={"color": styles.TEXT_PRIMARY},
    )


def create_tag_selector() -> rx.Component:
    """Selected Tags, existing Tag select, and create-by-text for New Issue."""
    return rx.vstack(
        _label("Tags"),
        rx.cond(
            AppState.create_selected_tags.length() > 0,
            rx.flex(
                rx.foreach(AppState.create_selected_tags, _remove_create_tag),
                wrap="wrap",
                align="center",
                gap="2",
                width="100%",
            ),
        ),
        rx.select(
            AppState.create_tag_select_items,
            value=AppState.create_tag_select_value,
            on_change=AppState.select_create_tag_name,
            placeholder=TAG_SELECT_PLACEHOLDER,
            position="popper",
            size="2",
            width="100%",
            disabled=AppState.create_tags_at_limit,
            custom_attrs={"aria-label": "Add existing tag"},
        ),
        rx.flex(
            rx.input(
                value=AppState.create_tag_draft,
                on_change=AppState.set_create_tag_draft,
                placeholder="Create a tag",
                max_length=TAG_MAX_LENGTH,
                width="100%",
                custom_attrs={"aria-label": "New tag name"},
            ),
            rx.button(
                "Add tag",
                type="button",
                variant="outline",
                size="2",
                on_click=AppState.add_create_tag_from_draft,
                disabled=AppState.is_creating_issue,
                style=styles.SECONDARY_BUTTON,
            ),
            align="center",
            gap="2",
            width="100%",
        ),
        rx.cond(
            AppState.create_tag_error != "",
            rx.text(
                AppState.create_tag_error,
                size="2",
                style={"color": styles.ACCENT_CRITICAL},
            ),
        ),
        rx.text(
            f"Up to {MAX_TAGS_PER_ISSUE} tags.",
            size="1",
            style={"color": styles.TEXT_MUTED},
        ),
        spacing="2",
        width="100%",
        align="stretch",
    )


def edit_tag_selector() -> rx.Component:
    """Selected Tags, existing Tag select, and create-by-text for Edit Issue."""
    return rx.vstack(
        _label("Tags"),
        rx.cond(
            AppState.edit_selected_tags.length() > 0,
            rx.flex(
                rx.foreach(AppState.edit_selected_tags, _remove_edit_tag),
                wrap="wrap",
                align="center",
                gap="2",
                width="100%",
            ),
        ),
        rx.select(
            AppState.edit_tag_select_items,
            value=AppState.edit_tag_select_value,
            on_change=AppState.select_edit_tag_name,
            placeholder=TAG_SELECT_PLACEHOLDER,
            position="popper",
            size="2",
            width="100%",
            disabled=AppState.edit_tags_at_limit,
            custom_attrs={"aria-label": "Add existing tag"},
        ),
        rx.flex(
            rx.input(
                value=AppState.edit_tag_draft,
                on_change=AppState.set_edit_tag_draft,
                placeholder="Create a tag",
                max_length=TAG_MAX_LENGTH,
                width="100%",
                custom_attrs={"aria-label": "New tag name"},
            ),
            rx.button(
                "Add tag",
                type="button",
                variant="outline",
                size="2",
                on_click=AppState.add_edit_tag_from_draft,
                disabled=AppState.is_saving_issue,
                style=styles.SECONDARY_BUTTON,
            ),
            align="center",
            gap="2",
            width="100%",
        ),
        rx.cond(
            AppState.edit_tag_error != "",
            rx.text(
                AppState.edit_tag_error,
                size="2",
                style={"color": styles.ACCENT_CRITICAL},
            ),
        ),
        rx.text(
            f"Up to {MAX_TAGS_PER_ISSUE} tags.",
            size="1",
            style={"color": styles.TEXT_MUTED},
        ),
        spacing="2",
        width="100%",
        align="stretch",
    )
