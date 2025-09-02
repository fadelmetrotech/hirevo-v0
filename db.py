from sqlalchemy import create_engine, Column, String, Integer, JSON, Text
from sqlalchemy.orm import declarative_base, sessionmaker

# 👉 Replace PASSWORD with your postgres password
DATABASE_URL = "postgresql://postgres:20122012@localhost:5432/tinymatcher"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

# ---------------- Tables ----------------
class Job(Base):
    __tablename__ = "jobs"
    id = Column(String, primary_key=True, index=True)
    role_title = Column(String)
    description = Column(Text)
    skills_required = Column(JSON)
    timezone = Column(String)
    budget_min = Column(Integer)
    budget_max = Column(Integer)


class Candidate(Base):
    __tablename__ = "candidates"
    id = Column(String, primary_key=True, index=True)
    name = Column(String)
    about = Column(Text)
    skills = Column(JSON)
    rate = Column(Integer)
    timezone = Column(String)
    years_exp = Column(Integer)
    last_active_days = Column(Integer)
    github_url = Column(String)


class Feedback(Base):
    __tablename__ = "feedback"
    id = Column(String, primary_key=True, index=True)
    job_id = Column(String)
    profile_id = Column(String)
    label = Column(String)
    comment = Column(Text)


class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password_hash = Column(String)


# Create all tables
Base.metadata.create_all(bind=engine)
