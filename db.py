"""SQLAlchemy models and DB session factory.
Integer primary keys across the board. Optional expanded fields.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional, List

from sqlalchemy import (
    create_engine, String, Integer, Text, ForeignKey, DateTime, Float, JSON
)
from sqlalchemy.orm import (
    DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker
)
from settings import settings

# --- Engine / Session ---
DATABASE_URL = settings.sqlalchemy_database_uri
IS_SQLITE = DATABASE_URL.startswith("sqlite")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if IS_SQLITE else {},
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    pass


class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    # expanded/optional fields
    role_title: Mapped[Optional[str]] = mapped_column(String(255))
    skills_required: Mapped[Optional[list]] = mapped_column(JSON)
    timezone: Mapped[Optional[str]] = mapped_column(String(32))
    budget_min: Mapped[Optional[int]] = mapped_column(Integer)
    budget_max: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    candidates: Mapped[List["Candidate"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )
    feedback: Mapped[List["Feedback"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )


class Candidate(Base):
    __tablename__ = "candidates"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255))
    skills: Mapped[Optional[list]] = mapped_column(JSON)
    resume_text: Mapped[Optional[str]] = mapped_column(Text)
    # additional optional attributes
    about: Mapped[Optional[str]] = mapped_column(Text)
    rate: Mapped[Optional[int]] = mapped_column(Integer)
    years_exp: Mapped[Optional[int]] = mapped_column(Integer)
    last_active_days: Mapped[Optional[int]] = mapped_column(Integer)
    timezone: Mapped[Optional[str]] = mapped_column(String(32))
    github_url: Mapped[Optional[str]] = mapped_column(String(512))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    job: Mapped["Job"] = relationship(back_populates="candidates")
    feedback: Mapped[List["Feedback"]] = relationship(
        back_populates="candidate", cascade="all, delete-orphan"
    )


class Feedback(Base):
    __tablename__ = "feedback"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"))
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidates.id", ondelete="CASCADE"))
    score: Mapped[Optional[float]] = mapped_column(Float)
    comments: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    job: Mapped["Job"] = relationship(back_populates="feedback")
    candidate: Mapped["Candidate"] = relationship(back_populates="feedback")


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
