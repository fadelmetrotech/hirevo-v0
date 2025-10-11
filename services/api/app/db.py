# services/api/app/db.py
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Falls back to the Docker Postgres on 5433 if env var not set
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5433/tm",
)

# future=True keeps SQLAlchemy 2.0 style
engine = create_engine(DATABASE_URL, future=True)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    future=True,
)

# FastAPI dependency
def get_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
