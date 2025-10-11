"""TM-010: core relational schema

Revision ID: 20251010_tm010
Revises: 20251010_init
Create Date: 2025-10-10

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "20251010_tm010"
down_revision = "20251010_init"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # users already exists in init; ensure indexes present (no-op if exist)
    # job_seekers
    op.create_table(
        "job_seekers",
        sa.Column("id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=True),
        sa.Column("desired_salary", sa.Integer(), nullable=True),
        sa.Column("skills", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )

    # startups
    op.create_table(
        "startups",
        sa.Column("id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("company_name", sa.String(length=200), nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=True),
        sa.Column("budget", sa.Integer(), nullable=True),
        sa.Column("required_skills", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )

    # resumes
    op.create_table(
        "resumes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("job_seeker_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("job_seekers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("object_key", sa.String(length=512), nullable=False),
        sa.Column("text", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )
    op.create_index("ix_resumes_job_seeker_id", "resumes", ["job_seeker_id"])

    # profiles_github
    op.create_table(
        "profiles_github",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("job_seeker_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("job_seekers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("username", sa.String(length=100), nullable=False),
        sa.Column("profile_url", sa.String(length=300), nullable=True),
        sa.Column("repo_count", sa.Integer(), nullable=True),
        sa.Column("followers", sa.Integer(), nullable=True),
        sa.Column("data", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("last_fetched", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.UniqueConstraint("username", name="uq_profiles_github_username"),
    )
    op.create_index("ix_profiles_github_job_seeker_id", "profiles_github", ["job_seeker_id"])

    # jobs
    op.create_table(
        "jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("startup_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("startups.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("level", sa.String(length=50), nullable=True),
        sa.Column("must_have_skills", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("nice_to_have_skills", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("timezone_overlap", sa.String(length=100), nullable=True),
        sa.Column("salary_min", sa.Integer(), nullable=True),
        sa.Column("salary_max", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="open"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )
    op.create_index("ix_jobs_startup_id", "jobs", ["startup_id"])
    op.create_index("ix_jobs_status", "jobs", ["status"])

    # embeddings
    op.create_table(
        "embeddings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("object_type", sa.String(length=32), nullable=False),
        sa.Column("object_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("model", sa.String(length=100), nullable=False),
        sa.Column("vector", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("dims", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )
    op.create_index("ix_embeddings_object", "embeddings", ["object_type", "object_id"])
    op.create_index("ix_embeddings_model", "embeddings", ["model"])

    # matches
    op.create_table(
        "matches",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_seeker_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("job_seekers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("reasons", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.UniqueConstraint("job_id", "job_seeker_id", name="uq_matches_job_seeker"),
    )
    op.create_index("ix_matches_job_id", "matches", ["job_id"])
    op.create_index("ix_matches_job_seeker_id", "matches", ["job_seeker_id"])

    # interview_predictions
    op.create_table(
        "interview_predictions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_seeker_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("job_seekers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("prob_pass", sa.Numeric(5, 4), nullable=False),
        sa.Column("features", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.UniqueConstraint("job_id", "job_seeker_id", name="uq_predictions_job_seeker"),
    )
    op.create_index("ix_predictions_job_id", "interview_predictions", ["job_id"])
    op.create_index("ix_predictions_job_seeker_id", "interview_predictions", ["job_seeker_id"])

    # cv_suggestions
    op.create_table(
        "cv_suggestions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("job_seeker_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("job_seekers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("resume_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("suggestion", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )
    op.create_index("ix_cv_suggestions_job_seeker_id", "cv_suggestions", ["job_seeker_id"])
    op.create_index("ix_cv_suggestions_resume_id", "cv_suggestions", ["resume_id"])


def downgrade() -> None:
    op.drop_index("ix_cv_suggestions_resume_id", table_name="cv_suggestions")
    op.drop_index("ix_cv_suggestions_job_seeker_id", table_name="cv_suggestions")
    op.drop_table("cv_suggestions")

    op.drop_index("ix_predictions_job_seeker_id", table_name="interview_predictions")
    op.drop_index("ix_predictions_job_id", table_name="interview_predictions")
    op.drop_table("interview_predictions")

    op.drop_index("ix_matches_job_seeker_id", table_name="matches")
    op.drop_index("ix_matches_job_id", table_name="matches")
    op.drop_table("matches")

    op.drop_index("ix_embeddings_model", table_name="embeddings")
    op.drop_index("ix_embeddings_object", table_name="embeddings")
    op.drop_table("embeddings")

    op.drop_index("ix_jobs_status", table_name="jobs")
    op.drop_index("ix_jobs_startup_id", table_name="jobs")
    op.drop_table("jobs")

    op.drop_index("ix_profiles_github_job_seeker_id", table_name="profiles_github")
    op.drop_table("profiles_github")

    op.drop_index("ix_resumes_job_seeker_id", table_name="resumes")
    op.drop_table("resumes")

    op.drop_table("startups")
    op.drop_table("job_seekers")
