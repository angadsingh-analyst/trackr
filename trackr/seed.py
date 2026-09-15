"""Insert the portfolio demo dataset when the Issue table is empty."""

import reflex as rx
from sqlmodel import select

from trackr.demo_data import materialize, parse_anchor_date, validate_dataset
from trackr.demo_seed import seed_into_session
from trackr.models import Issue


def seed() -> None:
    """Insert demo issues only if none exist. Never wipes existing rows."""
    anchor = parse_anchor_date(None)
    issues = materialize(anchor)
    validate_dataset(issues, anchor=anchor)
    with rx.session() as session:
        existing = session.exec(select(Issue.id).limit(1)).first()
        if existing is not None:
            print("Issues already exist; skipping seed.")
            return
        issue_count, activity = seed_into_session(session, issues, anchor)
        session.commit()
        print(f"Seeded {issue_count} issues and {activity} activity rows.")


if __name__ == "__main__":
    seed()
