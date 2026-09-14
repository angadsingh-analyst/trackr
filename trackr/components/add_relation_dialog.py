"""Add-relation dialog for Issue Detail."""

import reflex as rx

from trackr import styles
from trackr.constants import RELATION_TYPES
from trackr.state import AppState


def add_relation_dialog() -> rx.Component:
    """Choose a relation type and target Issue."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title("Add relation"),
            rx.dialog.description(
                "Link this issue to another issue. Required fields are marked."
            ),
            rx.vstack(
                rx.cond(
                    AppState.relation_error != "",
                    rx.text(
                        AppState.relation_error,
                        size="2",
                        style={"color": styles.ACCENT_CRITICAL},
                    ),
                ),
                rx.vstack(
                    rx.text("Relation type *", size="2", weight="medium"),
                    rx.select(
                        list(RELATION_TYPES),
                        value=AppState.relation_type_draft,
                        on_change=AppState.set_relation_type_draft,
                        position="popper",
                        size="2",
                        width="100%",
                        custom_attrs={"aria-label": "Relation type"},
                    ),
                    spacing="1",
                    width="100%",
                    align="stretch",
                ),
                rx.vstack(
                    rx.text("Related issue *", size="2", weight="medium"),
                    rx.select(
                        AppState.relation_candidate_labels,
                        value=AppState.relation_target_label,
                        on_change=AppState.set_relation_target_label,
                        position="popper",
                        size="2",
                        width="100%",
                        custom_attrs={"aria-label": "Related issue"},
                    ),
                    spacing="1",
                    width="100%",
                    align="stretch",
                ),
                rx.hstack(
                    rx.spacer(),
                    rx.button(
                        "Cancel",
                        type="button",
                        variant="outline",
                        size="2",
                        color_scheme="gray",
                        on_click=AppState.close_add_relation,
                        disabled=AppState.is_saving_relation,
                        style=styles.SECONDARY_BUTTON,
                    ),
                    rx.button(
                        rx.cond(
                            AppState.is_saving_relation,
                            "Adding...",
                            "Add relation",
                        ),
                        type="button",
                        variant="solid",
                        size="2",
                        on_click=AppState.save_relation,
                        disabled=AppState.is_saving_relation,
                        style={**styles.PRIMARY_BUTTON, **styles.MUTATION_BUTTON},
                    ),
                    spacing="3",
                    width="100%",
                    justify="end",
                    wrap="wrap",
                    class_name="mt-2",
                ),
                spacing="4",
                width="100%",
                align="stretch",
            ),
            style=styles.DIALOG_SURFACE,
        ),
        open=AppState.show_add_relation,
        on_open_change=AppState.set_add_relation_open,
    )
