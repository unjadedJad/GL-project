import uuid
from datetime import UTC, datetime
from decimal import Decimal

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import (
    AttemptStatus,
    Difficulty,
    ImportSourceType,
    ImportStatus,
    QuestionSource,
    Role,
)


def _now() -> datetime:
    return datetime.now(UTC)


def _enum(enum_cls, length: int = 20):
    # Stocké en VARCHAR (pas de type ENUM natif) : migrations plus simples.
    return sa.Enum(enum_cls, native_enum=False, length=length, create_constraint=False)


def _fk(target: str):
    return mapped_column(sa.ForeignKey(target, ondelete="CASCADE"), index=True)


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(sa.String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(sa.String(255))
    full_name: Mapped[str] = mapped_column(sa.String(255))
    role: Mapped[Role] = mapped_column(_enum(Role))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=_now
    )


class Quiz(Base):
    __tablename__ = "quizzes"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = _fk("users.id")
    title: Mapped[str] = mapped_column(sa.String(255))
    description: Mapped[str] = mapped_column(sa.Text, default="")
    duration_max_seconds: Mapped[int]
    network_margin_seconds: Mapped[int] = mapped_column(default=5)
    points_correct: Mapped[Decimal] = mapped_column(sa.Numeric(6, 2))
    points_wrong: Mapped[Decimal] = mapped_column(sa.Numeric(6, 2))
    is_published: Mapped[bool] = mapped_column(default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=_now
    )

    questions: Mapped[list["Question"]] = relationship(
        back_populates="quiz", cascade="all, delete-orphan"
    )
    draw_rules: Mapped[list["DrawRule"]] = relationship(
        back_populates="quiz", cascade="all, delete-orphan"
    )


class DrawRule(Base):
    __tablename__ = "draw_rules"
    __table_args__ = (sa.UniqueConstraint("quiz_id", "difficulty"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    quiz_id: Mapped[uuid.UUID] = _fk("quizzes.id")
    difficulty: Mapped[Difficulty] = mapped_column(_enum(Difficulty))
    question_count: Mapped[int]

    quiz: Mapped[Quiz] = relationship(back_populates="draw_rules")


class Question(Base):
    __tablename__ = "questions"
    __table_args__ = (
        sa.UniqueConstraint("quiz_id", "content_hash"),
        sa.Index("ix_questions_quiz_difficulty", "quiz_id", "difficulty"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    quiz_id: Mapped[uuid.UUID] = _fk("quizzes.id")
    text: Mapped[str] = mapped_column(sa.Text)
    difficulty: Mapped[Difficulty] = mapped_column(_enum(Difficulty))
    source: Mapped[QuestionSource] = mapped_column(
        _enum(QuestionSource), default=QuestionSource.MANUAL
    )
    external_id: Mapped[str | None] = mapped_column(sa.String(255))
    content_hash: Mapped[str] = mapped_column(sa.String(64))

    quiz: Mapped[Quiz] = relationship(back_populates="questions")
    choices: Mapped[list["Choice"]] = relationship(
        back_populates="question",
        cascade="all, delete-orphan",
        order_by="Choice.position",
    )


class Choice(Base):
    __tablename__ = "choices"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    question_id: Mapped[uuid.UUID] = _fk("questions.id")
    label: Mapped[str] = mapped_column(sa.Text)
    is_correct: Mapped[bool] = mapped_column(default=False)
    position: Mapped[int]

    question: Mapped[Question] = relationship(back_populates="choices")


class Attempt(Base):
    __tablename__ = "attempts"
    __table_args__ = (
        # Interdit deux tentatives simultanées d'un étudiant sur un même quiz
        sa.Index(
            "uq_attempt_in_progress",
            "student_id",
            "quiz_id",
            unique=True,
            postgresql_where=sa.text("status = 'IN_PROGRESS'"),
            sqlite_where=sa.text("status = 'IN_PROGRESS'"),
        ),
        # Classement : tentatives SUBMITTED d'un quiz triées par score
        sa.Index("ix_attempts_quiz_status_score", "quiz_id", "status", "score"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    quiz_id: Mapped[uuid.UUID] = _fk("quizzes.id")
    student_id: Mapped[uuid.UUID] = _fk("users.id")
    status: Mapped[AttemptStatus] = mapped_column(
        _enum(AttemptStatus), default=AttemptStatus.IN_PROGRESS
    )
    started_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))
    deadline_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))
    submitted_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    score: Mapped[Decimal | None] = mapped_column(sa.Numeric(8, 2))
    max_score: Mapped[Decimal | None] = mapped_column(sa.Numeric(8, 2))

    items: Mapped[list["AttemptQuestion"]] = relationship(
        back_populates="attempt",
        cascade="all, delete-orphan",
        order_by="AttemptQuestion.position",
    )


class AttemptQuestion(Base):
    __tablename__ = "attempt_questions"
    __table_args__ = (sa.UniqueConstraint("attempt_id", "question_id"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    attempt_id: Mapped[uuid.UUID] = _fk("attempts.id")
    question_id: Mapped[uuid.UUID] = _fk("questions.id")
    position: Mapped[int]
    selected_choice_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.ForeignKey("choices.id", ondelete="SET NULL")
    )
    is_correct: Mapped[bool | None]
    points_awarded: Mapped[Decimal | None] = mapped_column(sa.Numeric(6, 2))

    attempt: Mapped[Attempt] = relationship(back_populates="items")


class ImportJob(Base):
    __tablename__ = "import_jobs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    quiz_id: Mapped[uuid.UUID] = _fk("quizzes.id")
    created_by: Mapped[uuid.UUID] = _fk("users.id")
    source_type: Mapped[ImportSourceType] = mapped_column(_enum(ImportSourceType))
    filename: Mapped[str | None] = mapped_column(sa.String(255))
    total_rows: Mapped[int] = mapped_column(default=0)
    imported_rows: Mapped[int] = mapped_column(default=0)
    rejected_rows: Mapped[int] = mapped_column(default=0)
    status: Mapped[ImportStatus] = mapped_column(_enum(ImportStatus))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=_now
    )

    rejected: Mapped[list["RejectedRow"]] = relationship(
        back_populates="import_job", cascade="all, delete-orphan"
    )


class RejectedRow(Base):
    __tablename__ = "rejected_rows"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    import_job_id: Mapped[uuid.UUID] = _fk("import_jobs.id")
    line_number: Mapped[int]
    raw_content: Mapped[str] = mapped_column(sa.Text)
    reason: Mapped[str] = mapped_column(sa.String(500))

    import_job: Mapped[ImportJob] = relationship(back_populates="rejected")
