import enum
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CHAR,
    DECIMAL,
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    String,
    Table,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def uuid4_string() -> str:
    return str(uuid.uuid4())


class UserRole(str, enum.Enum):
    participant = "participant"
    jury = "jury"
    admin = "admin"


event_participants = Table(
    "event_participants",
    Base.metadata,
    Column("event_id", CHAR(36), ForeignKey("events.id", ondelete="CASCADE"), primary_key=True),
    Column("user_id", CHAR(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("registered_at", DateTime, server_default=func.current_timestamp(), nullable=False),
)

project_technologies = Table(
    "project_technologies",
    Base.metadata,
    Column("project_id", CHAR(36), ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True),
    Column("technology_id", CHAR(36), ForeignKey("technologies.id", ondelete="CASCADE"), primary_key=True),
)


class Event(Base):
    __tablename__ = "events"

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True, default=uuid4_string)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    slug: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    start_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    access_code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp(), nullable=False
    )
    participants: Mapped[list["User"]] = relationship(
        secondary=event_participants, back_populates="events"
    )
    projects: Mapped[list["Project"]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )
    topics: Mapped[list["EventTopic"]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True, default=uuid4_string)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(30))
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role"), default=UserRole.participant, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp(), nullable=False
    )
    events: Mapped[list[Event]] = relationship(
        secondary=event_participants, back_populates="participants"
    )
    projects: Mapped[list["Project"]] = relationship(back_populates="owner")


class Technology(Base):
    __tablename__ = "technologies"

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True, default=uuid4_string)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)


class EventTopic(Base):
    __tablename__ = "event_topics"
    __table_args__ = (UniqueConstraint("event_id", "slug", name="uq_event_topic_slug"),)

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True, default=uuid4_string)
    event_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    slug: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp(), nullable=False
    )
    event: Mapped[Event] = relationship(back_populates="topics")


class ParticipantTopicAssignment(Base):
    __tablename__ = "participant_topic_assignments"
    __table_args__ = (
        UniqueConstraint(
            "event_id", "participant_id", name="uq_assignment_participant_event"
        ),
        UniqueConstraint("event_id", "topic_id", name="uq_assignment_topic_event"),
    )

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True, default=uuid4_string)
    event_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    participant_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    topic_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("event_topics.id", ondelete="CASCADE"), nullable=False
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp(), nullable=False
    )
    topic: Mapped[EventTopic] = relationship()


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True, default=uuid4_string)
    event_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    repository_url: Mapped[str | None] = mapped_column(String(255))
    demo_url: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp(), nullable=False
    )
    event: Mapped[Event] = relationship(back_populates="projects")
    owner: Mapped[User] = relationship(back_populates="projects")
    technologies: Mapped[list[Technology]] = relationship(secondary=project_technologies)


class ProjectJuryAssignment(Base):
    __tablename__ = "project_jury_assignments"
    __table_args__ = (UniqueConstraint("project_id", "jury_id", name="uq_project_jury"),)

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True, default=uuid4_string)
    project_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    jury_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp(), nullable=False
    )


class Evaluation(Base):
    __tablename__ = "evaluations"
    __table_args__ = (
        UniqueConstraint("project_id", "jury_id", name="uq_evaluation_project_jury"),
    )

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True, default=uuid4_string)
    project_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    jury_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    criterion_one_score: Mapped[Decimal] = mapped_column(DECIMAL(3, 1), nullable=False)
    criterion_two_score: Mapped[Decimal] = mapped_column(DECIMAL(3, 1), nullable=False)
    criterion_three_score: Mapped[Decimal] = mapped_column(DECIMAL(3, 1), nullable=False)
    criterion_four_score: Mapped[Decimal] = mapped_column(DECIMAL(3, 1), nullable=False)
    total_score: Mapped[Decimal] = mapped_column(DECIMAL(4, 2), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
        nullable=False,
    )
