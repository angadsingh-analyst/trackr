"""Safe process health check. Never includes connection details."""

from __future__ import annotations

import os
from typing import Any

from sqlalchemy import create_engine, text
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route


def resolve_database_url() -> str:
    """Return the app database URL. Callers must not log or return this."""
    url = os.getenv("DATABASE_URL", "sqlite:///trackr.db")
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url.removeprefix("postgres://")
    return url


def check_database(connectable: Any | None = None) -> bool:
    """Return True when SELECT 1 succeeds. Does not log the URL."""
    engine = connectable
    owns_engine = False
    if engine is None:
        engine = create_engine(resolve_database_url())
        owns_engine = True
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
    finally:
        if owns_engine and engine is not None:
            engine.dispose()


def health_payload(connectable: Any | None = None) -> tuple[int, dict[str, object]]:
    """Return (status_code, body) for GET /health."""
    reachable = check_database(connectable)
    body: dict[str, object] = {
        "ok": reachable,
        "database": "reachable" if reachable else "unreachable",
    }
    return (200 if reachable else 503), body


def health_app(connectable: Any | None = None) -> Starlette:
    """Starlette app mounted via rx.App(api_transformer=...)."""

    async def health_route(_request: Request) -> JSONResponse:
        status, body = health_payload(connectable)
        return JSONResponse(body, status_code=status)

    return Starlette(routes=[Route("/health", health_route, methods=["GET"])])
