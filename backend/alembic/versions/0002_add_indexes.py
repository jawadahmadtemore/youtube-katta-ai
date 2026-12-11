"""Add indexes for the hot query paths."""
from alembic import op

revision = "0002_add_indexes"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

def upgrade():
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_projects_org_status", "projects", ["organization_id", "status"])
    op.create_index("ix_approvals_project_stage", "approvals", ["project_id", "stage"])
    op.create_index("ix_usage_org_provider", "usage_records", ["organization_id", "provider"])
    op.create_index("ix_analytics_video_id", "analytics", ["video_id"])

def downgrade():
    op.drop_index("ix_analytics_video_id", table_name="analytics")
    op.drop_index("ix_usage_org_provider", table_name="usage_records")
    op.drop_index("ix_approvals_project_stage", table_name="approvals")
    op.drop_index("ix_projects_org_status", table_name="projects")
    op.drop_index("ix_users_email", table_name="users")
