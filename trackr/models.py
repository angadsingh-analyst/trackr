"""Database models for Trackr."""

from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    """Return the current UTC time as a naive datetime.

    Naive UTC stays portable across SQLite and PostgreSQL timestamp columns.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Issue(SQLModel, table=True):
    """A tracked software issue."""

    id: int | None = Field(default=None, primary_key=True)
    title: str
    description: str = ""
    status: str = "Open"
    priority: str = "Medium"
    category: str = "General"
    assignee: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    resolved_at: datetime | None = None
    archived_at: datetime | None = None


class IssueActivity(SQLModel, table=True):
    """A persisted change to an Issue."""

    id: int | None = Field(default=None, primary_key=True)
    issue_id: int = Field(foreign_key="issue.id", index=True)
    event_type: str
    field_name: str | None = None
    old_value: str | None = None
    new_value: str | None = None
    created_at: datetime = Field(default_factory=utc_now)


class Tag(SQLModel, table=True):
    """Reusable workspace tag. Identity is normalized_name."""

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=32)
    normalized_name: str = Field(max_length=128, unique=True)
    created_at: datetime = Field(default_factory=utc_now)


class IssueTag(SQLModel, table=True):
    """Many-to-many link between Issue and Tag."""

    issue_id: int = Field(foreign_key="issue.id", primary_key=True)
    tag_id: int = Field(foreign_key="tag.id", primary_key=True, index=True)
