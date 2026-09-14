"""Disposable SQLite upgrade/downgrade for the M20 relation/parent migration."""

from datetime import datetime
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

PREVIOUS = "d4b8c1e27a90"
M20 = "e8f1c3a94b27"
ROOT = Path(__file__).resolve().parents[1]
CLOCK = datetime(2026, 9, 14, 12, 0, 0)


def _alembic_config(url: str) -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url)
    return config


def _issue_count(engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT COUNT(*) FROM issue")).scalar_one()


def _parent_values(engine) -> list:
    with engine.connect() as connection:
        return list(
            connection.execute(text("SELECT parent_issue_id FROM issue")).scalars()
        )


def _table_sql(engine, name: str) -> str:
    with engine.connect() as connection:
        row = connection.execute(
            text("SELECT sql FROM sqlite_master WHERE name = :name"),
            {"name": name},
        ).first()
    return (row[0] or "") if row is not None else ""


def _index_names(engine, table: str) -> set[str]:
    inspector = inspect(engine)
    return {index["name"] for index in inspector.get_indexes(table)}


def _insert_thirty_issues(engine) -> None:
    with engine.begin() as connection:
        for issue_id in range(1, 31):
            connection.execute(
                text(
                    "INSERT INTO issue ("
                    "id, title, description, status, priority, category, "
                    "assignee, created_at, updated_at, resolved_at, archived_at"
                    ") VALUES ("
                    ":id, :title, '', 'Open', 'Medium', 'General', "
                    "NULL, :clock, :clock, NULL, NULL)"
                ),
                {
                    "id": issue_id,
                    "title": f"Migrated issue {issue_id}",
                    "clock": CLOCK,
                },
            )


def test_m20_sqlite_upgrade_downgrade_reupgrade(tmp_path):
    db_path = tmp_path / "m20.db"
    url = "sqlite:///" + db_path.resolve().as_posix()
    config = _alembic_config(url)

    command.upgrade(config, PREVIOUS)
    engine = create_engine(url)
    try:
        _insert_thirty_issues(engine)
        assert _issue_count(engine) == 30
        inspector = inspect(engine)
        assert "parent_issue_id" not in {
            column["name"] for column in inspector.get_columns("issue")
        }
        assert "issuerelation" not in inspector.get_table_names()

        command.upgrade(config, M20)
        inspector = inspect(engine)
        issue_columns = {column["name"] for column in inspector.get_columns("issue")}
        assert "parent_issue_id" in issue_columns
        assert _issue_count(engine) == 30
        assert set(_parent_values(engine)) == {None}
        fks = inspector.get_foreign_keys("issue")
        assert any(
            fk["referred_table"] == "issue" and fk["constrained_columns"] == ["parent_issue_id"]
            for fk in fks
        )
        assert "ix_issue_parent_issue_id" in _index_names(engine, "issue")
        issue_sql = _table_sql(engine, "issue")
        assert "parent_issue_id IS NULL OR parent_issue_id != id" in issue_sql.replace(
            "\n", " "
        )

        assert "issuerelation" in inspector.get_table_names()
        relation_sql = _table_sql(engine, "issuerelation")
        flattened = " ".join(relation_sql.split())
        assert "source_issue_id != target_issue_id" in flattened
        assert "source_issue_id" in flattened and "target_issue_id" in flattened
        assert "relation_type" in flattened
        unique = inspector.get_unique_constraints("issuerelation")
        unique_cols = {tuple(item["column_names"]) for item in unique}
        indexes = inspector.get_indexes("issuerelation")
        unique_from_indexes = {
            tuple(index["column_names"])
            for index in indexes
            if index.get("unique")
        }
        assert (
            ("source_issue_id", "target_issue_id", "relation_type") in unique_cols
            or ("source_issue_id", "target_issue_id", "relation_type")
            in unique_from_indexes
        )
        assert "ix_issuerelation_target_issue_id" in _index_names(
            engine, "issuerelation"
        )

        command.downgrade(config, PREVIOUS)
        inspector = inspect(engine)
        assert "issuerelation" not in inspector.get_table_names()
        assert "parent_issue_id" not in {
            column["name"] for column in inspector.get_columns("issue")
        }
        assert _issue_count(engine) == 30

        command.upgrade(config, M20)
        inspector = inspect(engine)
        assert "parent_issue_id" in {
            column["name"] for column in inspector.get_columns("issue")
        }
        assert "issuerelation" in inspector.get_table_names()
        assert _issue_count(engine) == 30
        assert set(_parent_values(engine)) == {None}
    finally:
        engine.dispose()
