"""Compact search, filter, and sort controls for the Issues page."""

import reflex as rx

from trackr import styles
from trackr.constants import (
    CATEGORY_FILTERS,
    PRIORITY_FILTERS,
    SORT_OPTIONS,
    STATUS_FILTERS,
)
from trackr.state import AppState


def _filter_select(value, on_change, items: tuple[str, ...]) -> rx.Component:
    return rx.select(
        list(items),
        value=value,
        on_change=on_change,
        position="popper",
        size="2",
    )


def issue_filters() -> rx.Component:
    """Search, filter, sort, result count, and clear controls."""
    return rx.box(
        rx.flex(
            rx.box(
                rx.debounce_input(
                    rx.input(
                        value=AppState.search_query,
                        on_change=AppState.set_search_query,
                        placeholder="Search issues...",
                        size="2",
                        width="100%",
                    ),
                    debounce_timeout=300,
                    width="100%",
                ),
                rx.cond(
                    AppState.search_query != "",
                    rx.button(
                        "Clear search",
                        variant="ghost",
                        size="1",
                        on_click=AppState.clear_search_query,
                        class_name="mt-1",
                        style={"color": styles.TEXT_PRIMARY},
                    ),
                ),
                style={"minWidth": "200px", "flex": "1"},
            ),
            _filter_select(
                AppState.status_filter,
                AppState.set_status_filter,
                STATUS_FILTERS,
            ),
            _filter_select(
                AppState.priority_filter,
                AppState.set_priority_filter,
                PRIORITY_FILTERS,
            ),
            _filter_select(
                AppState.category_filter,
                AppState.set_category_filter,
                CATEGORY_FILTERS,
            ),
            _filter_select(
                AppState.sort_option,
                AppState.set_sort_option,
                SORT_OPTIONS,
            ),
            wrap="wrap",
            align="center",
            gap="3",
            width="100%",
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
                    style={"color": styles.TEXT_PRIMARY},
                ),
            ),
            justify="between",
            align="center",
            width="100%",
            class_name="mt-3",
        ),
        class_name="mt-6",
    )
