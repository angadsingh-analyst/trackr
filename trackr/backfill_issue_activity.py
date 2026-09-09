"""One-time Created activity for issues that have none.

Does not run on application startup. Safe to run more than once:
each Issue is skipped if it already has any activity rows.
"""

from __future__ import annotations

import reflex as rx
from sqlmodel import select

from trackr.constants import ACTIVITY_CREATED
from trackr.models import Issue, IssueActivity


def backfill() -> None:
    """Insert one created event per Issue that has no activity rows."""
    created = 0
    skipped = 0
    with rx.session() as session:
        issues = list(session.exec(select(Issue).order_by(Issue.id)).all())
        for issue in issues:
            if issue.id is None:
                continue
            existing = session.exec(
                select(IssueActivity.id).where(
                    IssueActivity.issue_id == issue.id
                ).limit(1)
            ).first()
            if existing is not None:
                skipped += 1
                continue
            session.add(
                IssueActivity(
                    issue_id=issue.id,
                    event_type=ACTIVITY_CREATED,
                    created_at=issue.created_at,
                )
            )
            created += 1
        session.commit()

    print(
        f"Created {created} activity row(s). "
        f"Skipped {skipped} issue(s) that already had activity."
    )


if __name__ == "__main__":
    backfill()
