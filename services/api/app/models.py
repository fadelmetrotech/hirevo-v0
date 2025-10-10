import uuid
from sqlalchemy import Column, Text, Numeric, JSON, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.sql import func

Base = declarative_base()

def uuid_pk():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"
    id = Column(UUID(as_uuid=False), primary_key=True, default=uuid_pk)
    email = Column(Text, unique=True, nullable=False)
    role = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    job_seeker = relationship("JobSeeker", uselist=False, back_populates="user")
    startup = relationship("Startup", uselist=False, back_populates="user")
    resumes = relationship("Resume", back_populates="user", cascade="all,delete")
    github_profiles = relationship("ProfileGitHub", back_populates="user", cascade="all,delete")

class JobSeeker(Base):
    __tablename__ = "job_seekers"
    id = Column(UUID(as_uuid=False), ForeignKey("users.id"), primary_key=True)
    full_name = Column(Text, nullable=False)
    timezone = Column(Text)
    desired_salary = Column(Numeric)
    skills = Column(JSON, nullable=False, default=list)
    linkedin_url = Column(Text)
    github_url = Column(Text)
    user = relationship("User", back_populates="job_seeker")
    matches = relationship("Match", back_populates="seeker")

class Startup(Base):
    __tablename__ = "startups"
    id = Column(UUID(as_uuid=False), ForeignKey("users.id"), primary_key=True)
    company_name = Column(Text, nullable=False)
    timezone = Column(Text)
    budget = Column(Numeric)
    required_skills = Column(JSON, nullable=False, default=list)
    website = Column(Text)
    user = relationship("User", back_populates="startup")
    jobs = relationship("Job", back_populates="startup")

class Resume(Base):
    __tablename__ = "resumes"
    id = Column(UUID(as_uuid=False), primary_key=True, default=uuid_pk)
    user_id = Column(UUID(as_uuid=False), ForeignKey("users.id"), nullable=False)
    object_key = Column(Text, nullable=False)
    mime_type = Column(Text, nullable=False)
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
    user = relationship("User", back_populates="resumes")

class ProfileGitHub(Base):
    __tablename__ = "profiles_github"
    id = Column(UUID(as_uuid=False), primary_key=True, default=uuid_pk)
    user_id = Column(UUID(as_uuid=False), ForeignKey("users.id"), nullable=False)
    username = Column(Text, nullable=False)
    repos_summary = Column(JSON, nullable=False, default=dict)
    fetched_at = Column(DateTime(timezone=True), server_default=func.now())
    user = relationship("User", back_populates="github_profiles")

class Job(Base):
    __tablename__ = "jobs"
    id = Column(UUID(as_uuid=False), primary_key=True, default=uuid_pk)
    startup_id = Column(UUID(as_uuid=False), ForeignKey("startups.id"), nullable=False)
    title = Column(Text, nullable=False)
    level = Column(Text)
    must_have_skills = Column(JSON, nullable=False, default=list)
    nice_to_have_skills = Column(JSON, nullable=False, default=list)
    timezone_overlap = Column(Text)
    salary_min = Column(Numeric)
    salary_max = Column(Numeric)
    status = Column(Text, nullable=False, default="open")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    startup = relationship("Startup", back_populates="jobs")
    matches = relationship("Match", back_populates="job")

class Embedding(Base):
    __tablename__ = "embeddings"
    id = Column(UUID(as_uuid=False), primary_key=True, default=uuid_pk)
    owner_id = Column(UUID(as_uuid=False), nullable=False)
    owner_type = Column(Text, nullable=False)  # job | job_seeker | resume
    qdrant_id = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Match(Base):
    __tablename__ = "matches"
    id = Column(UUID(as_uuid=False), primary_key=True, default=uuid_pk)
    job_id = Column(UUID(as_uuid=False), ForeignKey("jobs.id"), nullable=False)
    seeker_id = Column(UUID(as_uuid=False), ForeignKey("job_seekers.id"), nullable=False)
    score = Column(Numeric, nullable=False)
    reasons = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (UniqueConstraint('job_id', 'seeker_id', name='uq_job_seeker'),)
    job = relationship("Job", back_populates="matches")
    seeker = relationship("JobSeeker", back_populates="matches")
    interview_prediction = relationship("InterviewPrediction", uselist=False, back_populates="match")

class InterviewPrediction(Base):
    __tablename__ = "interview_predictions"
    id = Column(UUID(as_uuid=False), primary_key=True, default=uuid_pk)
    match_id = Column(UUID(as_uuid=False), ForeignKey("matches.id"), nullable=False)
    prob_pass = Column(Numeric, nullable=False)
    features = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    match = relationship("Match", back_populates="interview_prediction")

class CVSuggestion(Base):
    __tablename__ = "cv_suggestions"
    id = Column(UUID(as_uuid=False), primary_key=True, default=uuid_pk)
    seeker_id = Column(UUID(as_uuid=False), ForeignKey("job_seekers.id"), nullable=False)
    suggestions = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
