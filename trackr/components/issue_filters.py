"""Compact search, filter, and sort controls for the Issues page."""

import reflex as rx

from trackr import styles
from trackr.constants import (
    ASSIGNEE_FILTERS,
    CATEGORY_FILTERS,
    PRIORITY_FILTERS,
    SAVED_VIEW_NAMES,
    SORT_OPTIONS,
    STATUS_FILTERS,
)
from trackr.state import AppState


def _field_label(text: str) -> rx.Component:
    return rx.text(
        text,
        size="1",
        weight="medium",
        style={"color": styles.TEXT_SECONDARY},
    )


def _filter_select(value, on_change, items: tuple[str, ...], label: str) -> rx.Component:
    return rx.vstack(
        _field_label(label),
        rx.select(
            list(items),
            value=value,
            on_change=on_change,
            position="popper",
            size="2",
            variant="classic",
            custom_attrs={"aria-label": label},
            style={
                **styles.FILTER_CONTROL,
                "width": "100%",
            },
        ),
        spacing="1",
        align="stretch",
        style={"minWidth": "9rem", "flex": "1 1 9rem"},
    )


def _saved_view_chip(name: str) -> rx.Component:
    is_active = AppState.active_saved_view == name
    return rx.button(
        name,
        size="1",
        variant="outline",
        on_click=AppState.apply_saved_view(name),
        class_name="shrink-0",
        style={
            **styles.BUTTON_BASE,
            "paddingInline": "0.75rem",
            "paddingBlock": "0.25rem",
            "backgroundColor": rx.cond(is_active, styles.ACCENT_TINT, "transparent"),
            "color": rx.cond(is_active, styles.ACCENT, styles.TEXT_SECONDARY),
            "borderColor": rx.cond(is_active, styles.ACCENT, "transparent"),
            "_hover": {
                "backgroundColor": rx.cond(
                    is_active, styles.ACCENT_TINT, styles.BG_SECONDARY
                ),
                "color": rx.cond(is_active, styles.ACCENT, styles.TEXT_PRIMARY),
                "borderColor": rx.cond(is_active, styles.ACCENT, "transparent"),
            },
        },
    )


def issue_filters() -> rx.Component:
    """Search, filter, sort, result count, and clear controls."""
    return rx.box(
        rx.flex(
            *[_saved_view_chip(name) for name in SAVED_VIEW_NAMES],
            wrap="wrap",
            align="center",
            gap="2",
            width="100%",
            class_name="gap-2",
        ),
        rx.flex(
            rx.vstack(
                _field_label("Search"),
                rx.flex(
                    rx.debounce_input(
                        rx.input(
                            value=AppState.search_query,
                            on_change=AppState.set_search_query,
                            placeholder="Search issues...",
                            size="2",
                            variant="classic",
                            width="100%",
                            custom_attrs={"aria-label": "Search"},
                            style=styles.FILTER_CONTROL,
                        ),
                        debounce_timeout=300,
                        width="100%",
                    ),
                    rx.cond(
                        AppState.search_query != "",
                        rx.button(
                            "Clear search",
                            variant="ghost",
                            size="2",
                            on_click=AppState.clear_search_query,
                            style=styles.GHOST_BUTTON,
                        ),
                    ),
                    align="center",
                    gap="2",
                    wrap="nowrap",
                    width="100%",
                ),
                spacing="1",
                align="stretch",
                style={"minWidth": "12rem", "flex": "1 1 16rem"},
            ),
            _filter_select(
                AppState.status_filter,
                AppState.set_status_filter,
                STATUS_FILTERS,
                "Status",
            ),
            _filter_select(
                AppState.priority_filter,
                AppState.set_priority_filter,
                PRIORITY_FILTERS,
                "Priority",
            ),
            _filter_select(
                AppState.category_filter,
                AppState.set_category_filter,
                CATEGORY_FILTERS,
                "Category",
            ),
            _filter_select(
                AppState.assignee_filter,
                AppState.set_assignee_filter,
                ASSIGNEE_FILTERS,
                "Assignee",
            ),
            rx.vstack(
                _field_label("Tag"),
                rx.select(
                    AppState.tag_filter_items,
                    value=AppState.tag_filter_value,
                    on_change=AppState.set_tag_filter,
                    position="popper",
                    size="2",
                    variant="classic",
                    custom_attrs={"aria-label": "Tag"},
                    style={
                        **styles.FILTER_CONTROL,
                        "width": "100%",
                    },
                ),
                spacing="1",
                align="stretch",
                style={"minWidth": "9rem", "flex": "1 1 9rem"},
            ),
            _filter_select(
                AppState.sort_option,
                AppState.set_sort_option,
                SORT_OPTIONS,
                "Sort",
            ),
            wrap="wrap",
            align="end",
            gap="3",
            width="100%",
            class_name="mt-4",
        ),
        rx.flex(
            rx.text(
                AppState.issue_count_label,
                size="2",
                style={"color": styles.TEXT_SECONDARY},
            ),
            rx.cond(
                AppState.filters_active,
                rx.button(
                    "Clear filters",
                    variant="ghost",
                    size="2",
                    on_click=AppState.clear_filters,
                    style=styles.GHOST_BUTTON,
                ),
            ),
            justify="between",
            align="center",
            width="100%",
            class_name="mt-3",
        ),
        class_name="mt-6",
    )
