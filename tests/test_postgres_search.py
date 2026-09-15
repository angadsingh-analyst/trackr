"""Opt-in Postgres dialect checks. Never uses DATABASE_URL."""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy.pool import NullPool
from sqlmodel import Session, SQLModel, create_engine

from trackr.constants import DEFAULT_SORT, FILTER_ALL
from trackr.demo_data import materialize
from trackr.demo_seed import seed_into_session
from trackr.models import Issue, IssueActivity, IssueTag, Milestone, Tag  # noqa: F401
from trackr.queries.issues import filtered_issue_statement
from tests.conftest import postgres_test_url

pytestmark = pytest.mark.postgres


@pytest.fixture
def postgres_session():
    url = postgres_test_url()
    if url is None:
        pytest.skip("TRACKR_TEST_DATABASE_URL is unset or matches the app database")
    engine = create_engine(url, poolclass=NullPool)
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        seed_into_session(session, materialize(date(2026, 9, 14)), date(2026, 9, 14))
        session.commit()
        yield session
    SQLModel.metadata.drop_all(engine)
    engine.dispose()


def test_postgres_word_prefix_escape(postgres_session):
    rows = list(
        postgres_session.exec(
            filtered_issue_statement(
                "cate",
                FILTER_ALL,
                FILTER_ALL,
                FILTER_ALL,
                FILTER_ALL,
                None,
                DEFAULT_SORT,
            )
        ).all()
    )
    titles = [row.title for row in rows]
    assert "Category filter resets after navigation" in titles
    assert all("duplicate" not in title.lower() for title in titles)


def test_postgres_search_relevance(postgres_session):
    rows = list(
        postgres_session.exec(
            filtered_issue_statement(
                "search",
                FILTER_ALL,
                FILTER_ALL,
                FILTER_ALL,
                FILTER_ALL,
                None,
                DEFAULT_SORT,
            )
        ).all()
    )
    titles = [row.title for row in rows]
    assert titles[0].startswith("Search results")
    assert titles[-1].startswith("Slow query")
