"""Word-prefix search helpers and SQL relevance."""

from sqlmodel import Session

from trackr.constants import DEFAULT_SORT, FILTER_ALL
from trackr.issue_search import (
    description_match_parts,
    split_match,
    word_prefix_index,
)
from trackr.queries.issues import filtered_issue_statement


def _titles(session: Session, query: str) -> list[str]:
    rows = list(
        session.exec(
            filtered_issue_statement(
                query,
                FILTER_ALL,
                FILTER_ALL,
                FILTER_ALL,
                FILTER_ALL,
                None,
                DEFAULT_SORT,
            )
        ).all()
    )
    return [row.title for row in rows]


def test_cate_matches_category_not_duplicate():
    assert word_prefix_index("Category filter", "cate") == 0
    assert word_prefix_index("duplicate", "cate") < 0
    prefix, hit, suffix = split_match(
        "Category filter resets after navigation", "Cate"
    )
    assert hit == "Cate"
    prefix, hit, suffix = split_match(
        "Search results duplicate after a filter change", "cate"
    )
    assert hit == ""


def test_dup_and_auth_word_prefixes():
    assert word_prefix_index("Search results duplicate after a filter change", "dup") > 0
    assert word_prefix_index("Authentication redirect loops after logout", "auth") == 0


def test_seeded_cate_query(seeded_session):
    titles = _titles(seeded_session, "cate")
    assert "Category filter resets after navigation" in titles
    assert all("duplicate" not in title.lower() for title in titles)


def test_seeded_dup_query(seeded_session):
    titles = _titles(seeded_session, "dup")
    assert titles
    assert all("duplicate" in title.lower() for title in titles)


def test_seeded_auth_query(seeded_session):
    titles = _titles(seeded_session, "auth")
    assert any(title.startswith("Authentication") for title in titles)


def test_multi_word_login_session(seeded_session):
    titles = _titles(seeded_session, "login session")
    assert titles == ["Safari login session expires unexpectedly"]


def test_search_relevance_tiers(seeded_session):
    titles = _titles(seeded_session, "search")
    assert titles[0].startswith("Search results")
    assert titles[1].startswith("Search ignores")
    assert "Slow query when filtering large issue sets" in titles
    assert titles.index("Slow query when filtering large issue sets") > titles.index(
        "Search ignores description matches"
    )


def test_description_excerpt_and_title_suppresses():
    description = (
        "Combined search and priority filters time out above a few thousand "
        "rows. The query should use the existing indexes and return within a "
        "second."
    )
    excerpt, prefix, hit, suffix = description_match_parts(description, "search")
    assert hit.lower() == "search"
    assert excerpt
    assert excerpt != description
    assert "…" in excerpt or len(excerpt) < len(description)

    title = "Search ignores description matches"
    _prefix, title_hit, _suffix = split_match(title, "search")
    assert title_hit.lower() == "search"
    # AppState._to_issue_row only fills match_excerpt when title_hit is empty.
    assert title_hit


def test_like_wildcards_are_literal(seeded_session):
    assert _titles(seeded_session, "%") == []
    assert _titles(seeded_session, "_") == []
    assert _titles(seeded_session, "'") == []
