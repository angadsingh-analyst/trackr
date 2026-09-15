"""Isolated SQLite test fixtures. Never loads .env or DATABASE_URL."""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import event
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

# Never use the application DATABASE_URL. Keep a copy only for skip-safety.
_CAPTURED_APP_DATABASE_URL = os.environ.pop("DATABASE_URL", None)

from trackr.demo_data import materialize  # noqa: E402
from trackr.demo_seed import seed_into_session  # noqa: E402
from trackr.models import Issue, IssueActivity, IssueRelation, IssueTag, Milestone, Tag  # noqa: F401, E402


def _application_database_url() -> str | None:
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if not env_path.is_file():
        return None
    for line in env_path.read_text().splitlines():
        if line.startswith("DATABASE_URL="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "postgres: opt-in Postgres via TRACKR_TEST_DATABASE_URL",
    )


@pytest.fixture
def engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _connection_record) -> None:
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    SQLModel.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    with Session(engine) as db_session:
        yield db_session
        db_session.rollback()


@pytest.fixture
def seeded_session(session):
    seed_into_session(session, materialize(date(2026, 9, 14)), date(2026, 9, 14))
    session.commit()
    return session


def postgres_test_url() -> str | None:
    """Return a safe opt-in Postgres URL, or None if tests should skip."""
    url = os.environ.get("TRACKR_TEST_DATABASE_URL")
    if not url:
        return None
    app_url = _application_database_url()
    if app_url and url == app_url:
        return None
    if _CAPTURED_APP_DATABASE_URL and url == _CAPTURED_APP_DATABASE_URL:
        return None
    return url
