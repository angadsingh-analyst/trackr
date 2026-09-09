import os

import reflex as rx


def _database_url() -> str:
    """Return the active database URL, normalizing Neon-style Postgres URLs."""
    url = os.getenv("DATABASE_URL", "sqlite:///trackr.db")
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url.removeprefix("postgres://")
    return url


config = rx.Config(
    app_name="trackr",
    db_url=_database_url(),
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.TailwindV4Plugin(),
        rx.plugins.RadixThemesPlugin(),
    ]
)
