# Trackr

Issue tracking and analytics web application built with [Reflex](https://reflex.dev). Table and Board issue views, reusable issue tags, issue relationships and subtask tracking, archive/restore while preserving history, due dates, milestones, and grouped issue timelines.

## Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)

## Setup

```bash
uv sync --group dev
```

Development:

```bash
uv run pytest -m "not postgres"
uv run ruff check .
uv run reflex compile
```

`GET /health` on the Reflex backend reports database reachability without exposing connection details.

Optional Postgres search checks (never use the app `DATABASE_URL`):

```bash
uv run pytest -m postgres
```

Requires `TRACKR_TEST_DATABASE_URL` pointing at a dedicated test database.

## Database

Trackr supports:

- **SQLite** for simple local development (`sqlite:///trackr.db`)
- **PostgreSQL** when `DATABASE_URL` is set

Copy `.env.example` to `.env` and fill in the hosted PostgreSQL URL. `.env` is gitignored. Do not commit credentials.

Example (placeholder only):

```text
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:PORT/DATABASE
```

Some hosts also require SSL, for example `?sslmode=require` on the URL.

### SQLite (default)

With no `DATABASE_URL` and without `--env-file .env`, Trackr uses the local SQLite file.

```bash
uv run reflex db migrate
uv run python -m trackr.seed
uv run reflex run
```

### PostgreSQL

```bash
uv run --env-file .env reflex db migrate
uv run --env-file .env python -m trackr.migrate_sqlite_to_postgres
uv run --env-file .env reflex run
```

The copy script reads `trackr.db` and writes into PostgreSQL. It copies milestones, issues, tags, issue-tag links, and relations using a two-pass copy for parent links. It refuses to run if the destination already has issue, tag, or milestone rows. It preserves IDs and resets the PostgreSQL issue, tag, relation, and milestone ID sequences.

A backup of the SQLite file is kept as `trackr.db.backup`.

After model changes, generate a revision, inspect `alembic/versions/`, then apply:

```bash
uv run reflex db makemigrations --message "describe the change"
uv run --env-file .env reflex db migrate
```

## Run locally

SQLite:

```bash
uv run reflex run
```

PostgreSQL:

```bash
uv run --env-file .env reflex run
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

Issues filter/search views are shareable and bookmarkable via the URL.

## Demo dataset

Trackr ships with a deterministic 28-issue portfolio dataset. It is never
seeded automatically.

Timestamps are offsets from an anchor date at 12:00 UTC. Omitting
`--anchor-date` (or passing `today`) uses the current UTC date, so a later
seed still looks current. Pass `--anchor-date YYYY-MM-DD` to recreate the
same timestamps.

```bash
uv run python -m trackr.demo_seed
uv run python -m trackr.demo_seed --apply --target sqlite
uv run --env-file .env python -m trackr.demo_seed --apply --target postgres
uv run --env-file .env python -m trackr.demo_seed --apply --target both --anchor-date 2026-09-14
```

`--apply` is required to write. Without it, the command only prints a summary.

## Project structure

```text
trackr/
├── trackr/           # Application code
│   ├── trackr.py     # App entry point (rx.App)
│   ├── models.py     # SQLModel tables
│   ├── state.py      # Shared state and database reads
│   ├── seed.py       # One-time SQLite sample data
│   ├── migrate_sqlite_to_postgres.py
│   ├── template.py   # Shared page layout
│   ├── pages/        # Route pages
│   └── components/   # Reusable UI components
├── alembic/          # Database migrations
├── assets/           # Static assets
├── rxconfig.py       # Reflex configuration
├── .env.example      # DATABASE_URL placeholder
└── pyproject.toml    # Python project and dependencies
```
