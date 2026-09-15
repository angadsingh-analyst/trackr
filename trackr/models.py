"""Database models for Trackr."""

from datetime import date, datetime, timezone

from sqlalchemy import CheckConstraint, UniqueConstraint
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    """Return the current UTC time as a naive datetime.

    Naive UTC stays portable across SQLite and PostgreSQL timestamp columns.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Issue(SQLModel, table=True):
    """A tracked software issue."""

    __table_args__ = (
        CheckConstraint(
            "parent_issue_id IS NULL OR parent_issue_id != id",
            name="ck_issue_no_self_parent",
        ),
    )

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
    due_date: date | None = None
    milestone_id: int | None = Field(
        default=None, foreign_key="milestone.id", index=True
    )
    parent_issue_id: int | None = Field(
        default=None, foreign_key="issue.id", index=True
    )


class Milestone(SQLModel, table=True):
    """Lightweight planning container. Identity is the row id."""

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=80)
    description: str = Field(default="", max_length=500)
    due_date: date | None = None
    completed_at: datetime | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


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


class IssueRelation(SQLModel, table=True):
    """Directed or canonicalized link between two Issues."""

    __table_args__ = (
        UniqueConstraint(
            "source_issue_id",
            "target_issue_id",
            "relation_type",
            name="uq_issuerelation_endpoints_type",
        ),
        CheckConstraint(
            "source_issue_id != target_issue_id",
            name="ck_issuerelation_no_self",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    source_issue_id: int = Field(foreign_key="issue.id")
    target_issue_id: int = Field(foreign_key="issue.id", index=True)
    relation_type: str = Field(max_length=32)
    created_at: datetime = Field(default_factory=utc_now)
