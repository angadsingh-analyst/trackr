"""Disposable SQLite upgrade/downgrade for the M21 planning migration."""

from datetime import datetime
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

PREVIOUS = "e8f1c3a94b27"
M21 = "c91f4a82b7e0"
ROOT = Path(__file__).resolve().parents[1]
CLOCK = datetime(2026, 9, 14, 12, 0, 0)


def _alembic_config(url: str) -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url)
    return config


def _issue_count(engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT COUNT(*) FROM issue")).scalar_one()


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
                    "assignee, created_at, updated_at, resolved_at, archived_at, "
                    "parent_issue_id"
                    ") VALUES ("
                    ":id, :title, '', 'Open', 'Medium', 'General', "
                    "NULL, :clock, :clock, NULL, NULL, NULL)"
                ),
                {
                    "id": issue_id,
                    "title": f"Migrated issue {issue_id}",
                    "clock": CLOCK,
                },
            )


def test_m21_sqlite_upgrade_downgrade_reupgrade(tmp_path):
    db_path = tmp_path / "m21.db"
    url = "sqlite:///" + db_path.resolve().as_posix()
    config = _alembic_config(url)

    command.upgrade(config, PREVIOUS)
    engine = create_engine(url)
    try:
        _insert_thirty_issues(engine)
        assert _issue_count(engine) == 30
        inspector = inspect(engine)
        before_columns = {column["name"] for column in inspector.get_columns("issue")}
        assert "due_date" not in before_columns
        assert "milestone_id" not in before_columns
        assert "milestone" not in inspector.get_table_names()

        command.upgrade(config, M21)
        inspector = inspect(engine)
        issue_columns = {column["name"]: column for column in inspector.get_columns("issue")}
        assert "due_date" in issue_columns
        assert "milestone_id" in issue_columns
        assert str(issue_columns["due_date"]["type"]).upper().startswith("DATE")
        assert _issue_count(engine) == 30
        with engine.connect() as connection:
            due_values = list(
                connection.execute(text("SELECT due_date FROM issue")).scalars()
            )
            milestone_values = list(
                connection.execute(text("SELECT milestone_id FROM issue")).scalars()
            )
        assert set(due_values) == {None}
        assert set(milestone_values) == {None}
        assert "milestone" in inspector.get_table_names()
        milestone_columns = {
            column["name"]: column for column in inspector.get_columns("milestone")
        }
        assert str(milestone_columns["due_date"]["type"]).upper().startswith("DATE")
        fks = inspector.get_foreign_keys("issue")
        assert any(
            fk["referred_table"] == "milestone"
            and fk["constrained_columns"] == ["milestone_id"]
            for fk in fks
        )
        assert "ix_issue_milestone_id" in _index_names(engine, "issue")

        command.downgrade(config, PREVIOUS)
        inspector = inspect(engine)
        assert "milestone" not in inspector.get_table_names()
        after_columns = {column["name"] for column in inspector.get_columns("issue")}
        assert "due_date" not in after_columns
        assert "milestone_id" not in after_columns
        assert _issue_count(engine) == 30

        command.upgrade(config, M21)
        inspector = inspect(engine)
        assert "due_date" in {column["name"] for column in inspector.get_columns("issue")}
        assert "milestone" in inspector.get_table_names()
        assert _issue_count(engine) == 30
    finally:
        engine.dispose()
