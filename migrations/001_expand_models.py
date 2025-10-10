"""
Alembic-like migration script to expand Job and Candidate models.
Safe to apply on existing DB; adds nullable columns with defaults.
"""
from sqlalchemy import text
from sqlalchemy import Table, Column, Integer, String, Text, JSON, MetaData
from sqlalchemy.engine import Engine
from db import engine


def column_exists(conn, table: str, column: str) -> bool:
    q = text("""
        SELECT 1 FROM information_schema.columns
        WHERE table_name=:t AND column_name=:c
    """)
    try:
        return conn.execute(q, {"t": table, "c": column}).first() is not None
    except Exception:
        # SQLite fallback: try PRAGMA
        try:
            cols = conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
            return any(row[1] == column for row in cols)
        except Exception:
            return False


def upgrade(engine: Engine = engine):
    md = MetaData()
    md.bind = engine
    with engine.begin() as conn:
        # jobs table
        for name, col in (
            ("role_title", Column("role_title", String(255))),
            ("skills_required", Column("skills_required", JSON)),
            ("timezone", Column("timezone", String(32))),
            ("budget_min", Column("budget_min", Integer)),
            ("budget_max", Column("budget_max", Integer)),
        ):
            if not column_exists(conn, "jobs", name):
                conn.execute(text(f"ALTER TABLE jobs ADD COLUMN {name} {col.type}"))

        # candidates table
        for name, col in (
            ("skills", Column("skills", JSON)),
            ("resume_text", Column("resume_text", Text)),
            ("about", Column("about", Text)),
            ("rate", Column("rate", Integer)),
            ("years_exp", Column("years_exp", Integer)),
            ("last_active_days", Column("last_active_days", Integer)),
            ("timezone", Column("timezone", String(32))),
            ("github_url", Column("github_url", String(512))),
        ):
            if not column_exists(conn, "candidates", name):
                conn.execute(text(f"ALTER TABLE candidates ADD COLUMN {name} {col.type}"))


def downgrade(engine: Engine = engine):
    # No-op for safety (column drops omitted); implement if needed.
    pass


if __name__ == "__main__":
    upgrade()

