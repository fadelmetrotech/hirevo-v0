from __future__ import annotations
import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    Column, String, Integer, DateTime, ForeignKey, Float, Boolean,
    Text, UniqueConstraint, Index, Numeric
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import DeclarativeBase, relationship, Mapped, mapped_column


# ---------- Base ----------
class Base(DeclarativeBase):
    pass


# ---------- Users ----------
class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)  # "startup" | "job_seeker" | "admin"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    job_seeker: Mapped["JobSeeker"] = relationship(back_populates="user", uselist=False)
    startup: Mapped["Startup"] = relationship(back_populates="user", uselist=False)


# ---------- Job Seekers / Startups ----------
class JobSeeker(Base):
    __tablename__ = "job_seekers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    timezone: Mapped[Optional[str]] = mapped_column(String(64))
    desired_salary: Mapped[Optional[int]] = mapped_column(Integer)
    skills: Mapped[List[str]] = mapped_column(JSONB, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    user: Mapped[User] = relationship(back_populates="job_seeker")
    resumes: Mapped[List["Resume"]] = relationship(back_populates="job_seeker", cascade="all, delete-orphan")
    github_profiles: Mapped[List["ProfileGithub"]] = relationship(back_populates="job_seeker", cascade="all, delete-orphan")


class Startup(Base):
    __tablename__ = "startups"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    company_name: Mapped[str] = mapped_column(String(200), nullable=False)
    timezone: Mapped[Optional[str]] = mapped_column(String(64))
    budget: Mapped[Optional[int]] = mapped_column(Integer)
    required_skills: Mapped[List[str]] = mapped_column(JSONB, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    user: Mapped[User] = relationship(back_populates="startup")
    jobs: Mapped[List["Job"]] = relationship(back_populates="startup", cascade="all, delete-orphan")


# ---------- Resumes / GitHub profiles ----------
class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_seeker_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("job_seekers.id", ondelete="CASCADE"), nullable=False)
    object_key: Mapped[str] = mapped_column(String(512), nullable=False)  # e.g. minio key
    text: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    job_seeker: Mapped[JobSeeker] = relationship(back_populates="resumes")


class ProfileGithub(Base):
    __tablename__ = "profiles_github"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_seeker_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("job_seekers.id", ondelete="CASCADE"), nullable=False)
    username: Mapped[str] = mapped_column(String(100), nullable=False)
    profile_url: Mapped[Optional[str]] = mapped_column(String(300))
    repo_count: Mapped[Optional[int]] = mapped_column(Integer)
    followers: Mapped[Optional[int]] = mapped_column(Integer)
    data: Mapped[dict] = mapped_column(JSONB, default=dict)  # raw GitHub payloads
    last_fetched: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    job_seeker: Mapped[JobSeeker] = relationship(back_populates="github_profiles")

    __table_args__ = (
        UniqueConstraint("username", name="uq_profiles_github_username"),
        Index("ix_profiles_github_job_seeker_id", "job_seeker_id"),
    )


# ---------- Jobs ----------
class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    startup_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("startups.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    level: Mapped[Optional[str]] = mapped_column(String(50))  # junior/mid/senior/lead
    must_have_skills: Mapped[List[str]] = mapped_column(JSONB, default=list)
    nice_to_have_skills: Mapped[List[str]] = mapped_column(JSONB, default=list)
    timezone_overlap: Mapped[Optional[str]] = mapped_column(String(100))
    salary_min: Mapped[Optional[int]] = mapped_column(Integer)
    salary_max: Mapped[Optional[int]] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(32), default="open")  # open/closed/draft
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    startup: Mapped[Startup] = relationship(back_populates="jobs")


# ---------- Embeddings ----------
class Embedding(Base):
    __tablename__ = "embeddings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    object_type: Mapped[str] = mapped_column(String(32), nullable=False)  # resume|job|profile|other
    object_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    vector: Mapped[List[float]] = mapped_column(JSONB, nullable=False)  # store as JSON array for portability
    dims: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_embeddings_object", "object_type", "object_id"),
        Index("ix_embeddings_model", "model"),
    )


# ---------- Matches (ranking results cache/audit) ----------
class Match(Base):
    __tablename__ = "matches"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    job_seeker_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("job_seekers.id", ondelete="CASCADE"), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    reasons: Mapped[List[dict]] = mapped_column(JSONB, default=list)  # [{"label":..., "weight":...}]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("job_id", "job_seeker_id", name="uq_matches_job_seeker"),
        Index("ix_matches_job_id", "job_id"),
        Index("ix_matches_job_seeker_id", "job_seeker_id"),
    )


# ---------- Interview predictions ----------
class InterviewPrediction(Base):
    __tablename__ = "interview_predictions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    job_seeker_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("job_seekers.id", ondelete="CASCADE"), nullable=False)
    prob_pass: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)  # 0.0000–1.0000
    features: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("job_id", "job_seeker_id", name="uq_predictions_job_seeker"),
        Index("ix_predictions_job_id", "job_id"),
        Index("ix_predictions_job_seeker_id", "job_seeker_id"),
    )


# ---------- CV coach suggestions ----------
class CvSuggestion(Base):
    __tablename__ = "cv_suggestions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_seeker_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("job_seekers.id", ondelete="CASCADE"), nullable=False)
    resume_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("resumes.id", ondelete="SET NULL"))
    category: Mapped[str] = mapped_column(String(50), nullable=False)  # wording/layout/skills/gaps/etc
    suggestion: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_cv_suggestions_job_seeker_id", "job_seeker_id"),
        Index("ix_cv_suggestions_resume_id", "resume_id"),
    )
