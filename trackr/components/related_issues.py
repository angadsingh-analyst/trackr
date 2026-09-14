"""Related-issue groups on Issue Detail."""

from __future__ import annotations

import reflex as rx

from trackr import styles
from trackr.queries.relations import RelatedIssueRow
from trackr.state import AppState


def _related_row(row: RelatedIssueRow) -> rx.Component:
    return rx.flex(
        rx.hstack(
            rx.text(
                "#" + row["issue_id"].to_string(),
                size="1",
                style={"color": styles.TEXT_MUTED},
            ),
            rx.link(
                row["title"],
                href="/issues/" + row["issue_id"].to_string(),
                size="2",
                underline="none",
                class_name="break-words",
                style=styles.LINK,
            ),
            rx.text(row["status"], size="1", style={"color": styles.TEXT_SECONDARY}),
            rx.cond(
                row["is_archived"],
                rx.text("Archived", size="1", style={"color": styles.TEXT_MUTED}),
            ),
            spacing="2",
            wrap="wrap",
            align="center",
            class_name="min-w-0",
        ),
        rx.cond(
            AppState.detail_archived,
            rx.box(),
            rx.button(
                "Remove",
                type="button",
                variant="ghost",
                size="1",
                on_click=AppState.remove_relation(row["relation_id"]),
                disabled=AppState.is_removing_relation,
                custom_attrs={
                    "aria-label": "Remove relation to issue #"
                    + row["issue_id"].to_string()
                },
                style=styles.GHOST_BUTTON,
            ),
        ),
        justify="between",
        align="center",
        wrap="wrap",
        gap="2",
        width="100%",
        class_name="py-2",
        style=styles.LIST_ROW_HOVER,
    )


def _relation_group(title: str, rows) -> rx.Component:
    return rx.cond(
        rows.length() > 0,
        rx.box(
            rx.text(
                title,
                size="1",
                weight="medium",
                style={"color": styles.TEXT_MUTED},
            ),
            rx.vstack(
                rx.foreach(rows, _related_row),
                spacing="0",
                width="100%",
                class_name="mt-1",
            ),
            width="100%",
        ),
    )


def related_issues_section() -> rx.Component:
    """Grouped related Issues with optional add/remove actions."""
    return rx.box(
        rx.flex(
            rx.text(
                "Related issues",
                size="1",
                weight="medium",
                style={"color": styles.TEXT_MUTED},
            ),
            rx.cond(
                AppState.detail_archived,
                rx.box(),
                rx.button(
                    "Add relation",
                    variant="outline",
                    size="1",
                    on_click=AppState.open_add_relation,
                    style=styles.SECONDARY_BUTTON,
                ),
            ),
            justify="between",
            align="center",
            wrap="wrap",
            gap="2",
            width="100%",
        ),
        rx.cond(
            AppState.detail_has_relations,
            rx.vstack(
                _relation_group("Blocks", AppState.detail_rel_blocks),
                _relation_group("Blocked by", AppState.detail_rel_blocked_by),
                _relation_group("Relates to", AppState.detail_rel_relates_to),
                _relation_group("Duplicates", AppState.detail_rel_duplicates),
                _relation_group("Duplicated by", AppState.detail_rel_duplicated_by),
                spacing="4",
                width="100%",
                class_name="mt-3",
            ),
            rx.text(
                "No related issues.",
                size="2",
                class_name="mt-3",
                style={"color": styles.TEXT_SECONDARY},
            ),
        ),
        class_name="border px-6 py-5",
        style=styles.PANEL,
        width="100%",
    )
