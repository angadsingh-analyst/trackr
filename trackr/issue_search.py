"""Search match helpers for Issues. No I/O.

Matching is case-insensitive word-prefix: a token hits when it starts the
field or follows a space or common punctuation (- _ / ( [ .).
"""

from __future__ import annotations

from sqlalchemy import and_, case, or_
from sqlalchemy.sql.elements import ColumnElement

LIKE_ESCAPE = "\\"
EXCERPT_MAX = 110
WORD_PREFIX_SEPARATORS = (" ", "-", "_", "/", "(", "[", ".")


def search_tokens(query: str) -> list[str]:
    """Whitespace-separated query tokens, preserving order."""
    return [part for part in query.strip().split() if part]


def escape_like(query: str) -> str:
    """Escape LIKE wildcards so %, _, and \\ match literally."""
    return query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def like_prefix(query: str) -> str:
    return f"{escape_like(query)}%"


def _is_word_boundary(text: str, index: int) -> bool:
    if index <= 0:
        return True
    previous = text[index - 1]
    return previous in WORD_PREFIX_SEPARATORS or previous.isspace()


def word_prefix_index(text: str, token: str) -> int:
    """First index where token starts a word, or -1."""
    if not text or not token:
        return -1
    lowered = text.lower()
    needle = token.lower()
    start = 0
    while True:
        index = lowered.find(needle, start)
        if index < 0:
            return -1
        if _is_word_boundary(text, index):
            return index
        start = index + 1


def first_prefix_match(text: str, query: str) -> tuple[int, int]:
    """Index and length of the first word-prefix hit for the query or a token."""
    stripped = query.strip()
    if not stripped or not text:
        return -1, 0
    index = word_prefix_index(text, stripped)
    if index >= 0:
        return index, len(stripped)
    for token in search_tokens(stripped):
        index = word_prefix_index(text, token)
        if index >= 0:
            return index, len(token)
    return -1, 0


def split_match(text: str, query: str) -> tuple[str, str, str]:
    """Split text around the first word-prefix match."""
    index, length = first_prefix_match(text, query)
    if index < 0:
        return text, "", ""
    end = index + length
    return text[:index], text[index:end], text[end:]


def description_match_parts(
    description: str, query: str
) -> tuple[str, str, str, str]:
    """Return excerpt, prefix, hit, suffix around the first word-prefix match."""
    if not query or not description:
        return "", "", "", ""
    index, match_len = first_prefix_match(description, query)
    if index < 0:
        return "", "", "", ""

    extra = max(EXCERPT_MAX - match_len, 0)
    before_budget = extra // 2
    start = max(0, index - before_budget)
    end = min(len(description), index + match_len + (extra - before_budget))
    if start == 0:
        end = min(len(description), EXCERPT_MAX)
    if end == len(description):
        start = max(0, end - EXCERPT_MAX)
    if start > 0 and description[start - 1] not in " \n":
        space = description.find(" ", start, index)
        if space != -1:
            start = space + 1

    chunk = description[start:end]
    lead = len(chunk) - len(chunk.lstrip())
    chunk = chunk.strip()
    local = index - start - lead
    if local < 0 or local + match_len > len(chunk):
        local, match_len = first_prefix_match(chunk, query)
        if local < 0:
            return "", "", "", ""
    before = chunk[:local]
    hit = chunk[local : local + match_len]
    after = chunk[local + match_len :]
    prefix = ("…" if start > 0 else "") + before
    suffix = after + ("…" if end < len(description) else "")
    excerpt = prefix + hit + suffix
    return excerpt, prefix, hit, suffix


def word_prefix_clause(column, token: str) -> ColumnElement:
    """True when token starts the column or follows a word-prefix separator."""
    escaped = escape_like(token)
    clauses = [column.ilike(f"{escaped}%", escape=LIKE_ESCAPE)]
    for separator in WORD_PREFIX_SEPARATORS:
        clauses.append(
            column.ilike(
                f"%{escape_like(separator)}{escaped}%",
                escape=LIKE_ESCAPE,
            )
        )
    return or_(*clauses)


def search_match_clause(title_column, description_column, query: str):
    """All query tokens appear as word prefixes in title or description."""
    tokens = search_tokens(query)
    if not tokens:
        return None
    return and_(
        *[
            or_(
                word_prefix_clause(title_column, token),
                word_prefix_clause(description_column, token),
            )
            for token in tokens
        ]
    )


def search_relevance_clause(title_column, query: str):
    """0 = title starts with the full query, 1 = all tokens in title, 2 = else."""
    tokens = search_tokens(query)
    title_starts = title_column.ilike(like_prefix(query.strip()), escape=LIKE_ESCAPE)
    if not tokens:
        return case((title_starts, 0), else_=2)
    title_tokens = and_(
        *[word_prefix_clause(title_column, token) for token in tokens]
    )
    return case(
        (title_starts, 0),
        (title_tokens, 1),
        else_=2,
    )
