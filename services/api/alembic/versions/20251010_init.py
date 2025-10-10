"""init core tables"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20251010_init'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto;")
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column('email', sa.Text(), nullable=False, unique=True),
        sa.Column('role', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_table(
        'job_seekers',
        sa.Column('id', postgresql.UUID(as_uuid=False), sa.ForeignKey('users.id'), primary_key=True),
        sa.Column('full_name', sa.Text(), nullable=False),
        sa.Column('timezone', sa.Text()),
        sa.Column('desired_salary', sa.Numeric()),
        sa.Column('skills', postgresql.JSONB(), nullable=False, server_default='[]'),
        sa.Column('linkedin_url', sa.Text()),
        sa.Column('github_url', sa.Text()),
    )
    op.create_table(
        'startups',
        sa.Column('id', postgresql.UUID(as_uuid=False), sa.ForeignKey('users.id'), primary_key=True),
        sa.Column('company_name', sa.Text(), nullable=False),
        sa.Column('timezone', sa.Text()),
        sa.Column('budget', sa.Numeric()),
        sa.Column('required_skills', postgresql.JSONB(), nullable=False, server_default='[]'),
        sa.Column('website', sa.Text()),
    )
    op.create_table(
        'resumes',
        sa.Column('id', postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=False), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('object_key', sa.Text(), nullable=False),
        sa.Column('mime_type', sa.Text(), nullable=False),
        sa.Column('uploaded_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_table(
        'profiles_github',
        sa.Column('id', postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=False), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('username', sa.Text(), nullable=False),
        sa.Column('repos_summary', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('fetched_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_table(
        'jobs',
        sa.Column('id', postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column('startup_id', postgresql.UUID(as_uuid=False), sa.ForeignKey('startups.id'), nullable=False),
        sa.Column('title', sa.Text(), nullable=False),
        sa.Column('level', sa.Text()),
        sa.Column('must_have_skills', postgresql.JSONB(), nullable=False, server_default='[]'),
        sa.Column('nice_to_have_skills', postgresql.JSONB(), nullable=False, server_default='[]'),
        sa.Column('timezone_overlap', sa.Text()),
        sa.Column('salary_min', sa.Numeric()),
        sa.Column('salary_max', sa.Numeric()),
        sa.Column('status', sa.Text(), nullable=False, server_default=sa.text("'open'")),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_table(
        'embeddings',
        sa.Column('id', postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column('owner_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('owner_type', sa.Text(), nullable=False),
        sa.Column('qdrant_id', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_table(
        'matches',
        sa.Column('id', postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column('job_id', postgresql.UUID(as_uuid=False), sa.ForeignKey('jobs.id'), nullable=False),
        sa.Column('seeker_id', postgresql.UUID(as_uuid=False), sa.ForeignKey('job_seekers.id'), nullable=False),
        sa.Column('score', sa.Numeric(), nullable=False),
        sa.Column('reasons', postgresql.JSONB(), nullable=False, server_default='[]'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('job_id', 'seeker_id', name='uq_job_seeker')
    )
    op.create_table(
        'interview_predictions',
        sa.Column('id', postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column('match_id', postgresql.UUID(as_uuid=False), sa.ForeignKey('matches.id'), nullable=False),
        sa.Column('prob_pass', sa.Numeric(), nullable=False),
        sa.Column('features', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_table(
        'cv_suggestions',
        sa.Column('id', postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column('seeker_id', postgresql.UUID(as_uuid=False), sa.ForeignKey('job_seekers.id'), nullable=False),
        sa.Column('suggestions', postgresql.JSONB(), nullable=False, server_default='[]'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )

def downgrade():
    op.drop_table('cv_suggestions')
    op.drop_table('interview_predictions')
    op.drop_table('matches')
    op.drop_table('embeddings')
    op.drop_table('jobs')
    op.drop_table('profiles_github')
    op.drop_table('resumes')
    op.drop_table('startups')
    op.drop_table('job_seekers')
    op.drop_table('users')
