"""Add the Shorts flag and render attempt counter (Step 2 + Step 5, v1.1)."""
import sqlalchemy as sa
from alembic import op

revision = "0003_shorts_and_render_attempts"
down_revision = "0002_add_indexes"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("projects", sa.Column("is_shorts", sa.Boolean(),
                                        server_default=sa.false(), nullable=False))
    op.add_column("render_jobs", sa.Column("is_shorts", sa.Boolean(),
                                           server_default=sa.false(), nullable=False))
    op.add_column("render_jobs", sa.Column("attempts", sa.Integer(),
                                           server_default="0", nullable=False))


def downgrade():
    op.drop_column("render_jobs", "attempts")
    op.drop_column("render_jobs", "is_shorts")
    op.drop_column("projects", "is_shorts")
