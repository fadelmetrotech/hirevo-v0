"""add created_at to job_seekers"""

from alembic import op
import sqlalchemy as sa

# Revision identifiers, used by Alembic.
revision = "20251010_add_created_at_seekers"
down_revision = "20251010_init"  # keep as your previous revision id
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "job_seekers",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("job_seekers", "created_at")
