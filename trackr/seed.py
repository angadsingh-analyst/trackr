"""Seed the local Trackr database with sample issues."""

from datetime import timedelta

import reflex as rx
from sqlmodel import select

from trackr.models import Issue, utc_now

SAMPLE_ISSUES: list[dict] = [
    {
        "title": "Authentication timeout on Safari",
        "description": "Safari users are signed out after a few minutes even when the session should still be valid.",
        "status": "Open",
        "priority": "Critical",
        "category": "Authentication",
        "assignee": "Priya Shah",
        "days_ago": 1,
        "resolved": False,
    },
    {
        "title": "CSV export uses incorrect date format",
        "description": "Exported dates use MM/DD/YYYY regardless of the workspace locale.",
        "status": "Open",
        "priority": "Medium",
        "category": "Data",
        "assignee": "Noah Kim",
        "days_ago": 2,
        "resolved": False,
    },
    {
        "title": "Dashboard becomes slow with large datasets",
        "description": "The dashboard takes several seconds to render when a project has thousands of issues.",
        "status": "In Progress",
        "priority": "High",
        "category": "Performance",
        "assignee": "Elena Rossi",
        "days_ago": 3,
        "resolved": False,
    },
    {
        "title": "Password reset email delayed",
        "description": "Reset emails sometimes arrive more than ten minutes after the request.",
        "status": "In Progress",
        "priority": "High",
        "category": "Authentication",
        "assignee": None,
        "days_ago": 4,
        "resolved": False,
    },
    {
        "title": "Mobile navigation overlaps page header",
        "description": "On narrow screens the mobile nav covers the first heading on every page.",
        "status": "Open",
        "priority": "Medium",
        "category": "Frontend",
        "assignee": "Jordan Lee",
        "days_ago": 5,
        "resolved": False,
    },
    {
        "title": "Search returns duplicate records",
        "description": "Issue search results include the same record more than once for some queries.",
        "status": "Open",
        "priority": "Low",
        "category": "Backend",
        "assignee": None,
        "days_ago": 6,
        "resolved": False,
    },
    {
        "title": "API error message missing useful detail",
        "description": "Failed API responses only return a generic error, which makes debugging difficult.",
        "status": "Resolved",
        "priority": "Medium",
        "category": "Backend",
        "assignee": "Elena Rossi",
        "days_ago": 8,
        "resolved": True,
    },
    {
        "title": "Settings page fails to retain preference",
        "description": "Notification preferences revert to the default after a page refresh.",
        "status": "Resolved",
        "priority": "Low",
        "category": "Frontend",
        "assignee": "Jordan Lee",
        "days_ago": 10,
        "resolved": True,
    },
]


def seed() -> None:
    """Insert sample issues if the table is empty."""
    now = utc_now()

    with rx.session() as session:
        existing = session.exec(select(Issue)).first()
        if existing is not None:
            print("Issues already exist; skipping seed.")
            return

        for item in SAMPLE_ISSUES:
            created_at = now - timedelta(days=item["days_ago"])
            resolved_at = created_at + timedelta(hours=6) if item["resolved"] else None
            session.add(
                Issue(
                    title=item["title"],
                    description=item["description"],
                    status=item["status"],
                    priority=item["priority"],
                    category=item["category"],
                    assignee=item["assignee"],
                    created_at=created_at,
                    updated_at=resolved_at or created_at,
                    resolved_at=resolved_at,
                )
            )

        session.commit()
        print(f"Seeded {len(SAMPLE_ISSUES)} issues.")


if __name__ == "__main__":
    seed()
