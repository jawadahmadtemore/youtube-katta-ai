"""Initial migration: create all tables (users, orgs, projects, pipeline, YouTube, analytics)."""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("organizations", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False), sa.Column("slug", sa.String(200), nullable=False),
        sa.Column("plan", sa.String(50), server_default="free"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("slug"))
    op.create_table("users", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False), sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(200), server_default=""), sa.Column("role", sa.String(20), server_default="editor"),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true()),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("email"))
    op.create_table("teams", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False), sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("team_memberships", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("role", sa.String(20), server_default="editor"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("api_credentials", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("provider", sa.String(100), nullable=False), sa.Column("label", sa.String(200), server_default=""),
        sa.Column("encrypted_value", sa.Text(), nullable=False), sa.Column("is_active", sa.Boolean(), server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("youtube_channels", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("youtube_channel_id", sa.String(100), server_default=""), sa.Column("title", sa.String(300), server_default=""),
        sa.Column("handle", sa.String(200), server_default=""), sa.Column("subscriber_count", sa.Integer(), server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("oauth_connections", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("channel_id", sa.Integer(), sa.ForeignKey("youtube_channels.id")),
        sa.Column("provider", sa.String(50), server_default="google"),
        sa.Column("encrypted_access_token", sa.Text(), server_default=""), sa.Column("encrypted_refresh_token", sa.Text(), server_default=""),
        sa.Column("scopes", sa.JSON(), server_default="[]"), sa.Column("expires_at", sa.String(50), server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("projects", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("channel_id", sa.Integer(), sa.ForeignKey("youtube_channels.id")),
        sa.Column("title", sa.String(300), nullable=False), sa.Column("description", sa.Text(), server_default=""),
        sa.Column("niche", sa.String(200), server_default=""), sa.Column("language", sa.String(10), server_default="en"),
        sa.Column("type", sa.String(20), server_default="long_form"), sa.Column("status", sa.String(20), server_default="draft"),
        sa.Column("stage", sa.String(30), server_default="IDEA"), sa.Column("target_duration_seconds", sa.Integer(), server_default="600"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    # Pipeline tables (research/scripts/storyboards/scenes, production, uploads, analytics, audit)
    for name, cols in _pipeline_tables().items():
        op.create_table(name, *cols)
    op.create_table("ai_providers", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False), sa.Column("kind", sa.String(50), nullable=False),
        sa.Column("model", sa.String(100), server_default=""), sa.Column("is_enabled", sa.Boolean(), server_default=sa.true()),
        sa.Column("priority", sa.Integer(), server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("usage_records", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("provider", sa.String(100), nullable=False), sa.Column("model", sa.String(100), server_default=""),
        sa.Column("units", sa.Float(), server_default="0"), sa.Column("unit_type", sa.String(20), server_default="tokens"),
        sa.Column("cost_usd", sa.Float(), server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("notifications", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(300), nullable=False), sa.Column("body", sa.Text(), server_default=""),
        sa.Column("kind", sa.String(50), server_default="info"), sa.Column("is_read", sa.Boolean(), server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("audit_logs", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id")),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("action", sa.String(200), nullable=False), sa.Column("entity", sa.String(100), server_default=""),
        sa.Column("entity_id", sa.Integer()), sa.Column("detail", sa.JSON(), server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))

def _ts():
    return [sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)]

def _pipeline_tables():
    return {
        "video_ideas": [sa.Column("id", sa.Integer(), primary_key=True), sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False), sa.Column("title", sa.String(300), nullable=False), sa.Column("angle", sa.Text(), server_default=""), sa.Column("score", sa.Float(), server_default="0"), sa.Column("status", sa.String(50), server_default="proposed"), *_ts()],
        "research": [sa.Column("id", sa.Integer(), primary_key=True), sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False), sa.Column("idea_id", sa.Integer(), sa.ForeignKey("video_ideas.id")), sa.Column("sources", sa.JSON(), server_default="[]"), sa.Column("outline", sa.JSON(), server_default="[]"), sa.Column("brief", sa.Text(), server_default=""), sa.Column("keywords", sa.JSON(), server_default="[]"), *_ts()],
        "scripts": [sa.Column("id", sa.Integer(), primary_key=True), sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False), sa.Column("title", sa.String(300), server_default=""), sa.Column("body", sa.Text(), server_default=""), sa.Column("format", sa.String(50), server_default="long_form"), sa.Column("language", sa.String(10), server_default="en"), sa.Column("word_count", sa.Integer(), server_default="0"), sa.Column("version", sa.Integer(), server_default="1"), *_ts()],
        "script_versions": [sa.Column("id", sa.Integer(), primary_key=True), sa.Column("script_id", sa.Integer(), sa.ForeignKey("scripts.id"), nullable=False), sa.Column("version", sa.Integer(), nullable=False), sa.Column("body", sa.Text(), server_default=""), sa.Column("change_note", sa.String(500), server_default=""), *_ts()],
        "storyboards": [sa.Column("id", sa.Integer(), primary_key=True), sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False), sa.Column("script_id", sa.Integer(), sa.ForeignKey("scripts.id")), sa.Column("timeline", sa.JSON(), server_default="[]"), sa.Column("total_duration_seconds", sa.Integer(), server_default="0"), *_ts()],
        "scenes": [sa.Column("id", sa.Integer(), primary_key=True), sa.Column("storyboard_id", sa.Integer(), sa.ForeignKey("storyboards.id"), nullable=False), sa.Column("index", sa.Integer(), server_default="0"), sa.Column("narration", sa.Text(), server_default=""), sa.Column("visual_prompt", sa.Text(), server_default=""), sa.Column("duration_seconds", sa.Float(), server_default="5"), *_ts()],
        "media_assets": [sa.Column("id", sa.Integer(), primary_key=True), sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False), sa.Column("kind", sa.String(50), nullable=False), sa.Column("storage_key", sa.String(500), nullable=False), sa.Column("url", sa.String(1000), server_default=""), sa.Column("prompt", sa.Text(), server_default=""), sa.Column("width", sa.Integer(), server_default="0"), sa.Column("height", sa.Integer(), server_default="0"), sa.Column("duration_seconds", sa.Float(), server_default="0"), *_ts()],
        "voiceovers": [sa.Column("id", sa.Integer(), primary_key=True), sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False), sa.Column("script_id", sa.Integer(), sa.ForeignKey("scripts.id")), sa.Column("provider", sa.String(100), server_default="mock"), sa.Column("voice", sa.String(100), server_default=""), sa.Column("language", sa.String(10), server_default="en"), sa.Column("storage_key", sa.String(500), server_default=""), sa.Column("duration_seconds", sa.Float(), server_default="0"), sa.Column("status", sa.String(20), server_default="queued"), *_ts()],
        "render_jobs": [sa.Column("id", sa.Integer(), primary_key=True), sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False), sa.Column("aspect_ratio", sa.String(10), server_default="16:9"), sa.Column("resolution", sa.String(20), server_default="1920x1080"), sa.Column("status", sa.String(20), server_default="queued"), sa.Column("progress", sa.Float(), server_default="0"), sa.Column("output_key", sa.String(500), server_default=""), sa.Column("ffmpeg_command", sa.Text(), server_default=""), sa.Column("error", sa.Text(), server_default=""), *_ts()],
        "thumbnails": [sa.Column("id", sa.Integer(), primary_key=True), sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False), sa.Column("storage_key", sa.String(500), server_default=""), sa.Column("variant", sa.String(50), server_default="A"), sa.Column("ctr_estimate", sa.Float(), server_default="0"), sa.Column("is_selected", sa.Integer(), server_default="0"), *_ts()],
        "seo_metadata": [sa.Column("id", sa.Integer(), primary_key=True), sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False), sa.Column("title", sa.String(200), server_default=""), sa.Column("description", sa.Text(), server_default=""), sa.Column("tags", sa.JSON(), server_default="[]"), sa.Column("hashtags", sa.JSON(), server_default="[]"), sa.Column("chapters", sa.JSON(), server_default="[]"), sa.Column("seo_score", sa.Float(), server_default="0"), *_ts()],
        "approvals": [sa.Column("id", sa.Integer(), primary_key=True), sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False), sa.Column("stage", sa.String(50), nullable=False), sa.Column("kind", sa.String(20), server_default="stage"), sa.Column("status", sa.String(30), server_default="pending"), sa.Column("requested_by_id", sa.Integer(), sa.ForeignKey("users.id")), sa.Column("decided_by_id", sa.Integer(), sa.ForeignKey("users.id")), sa.Column("note", sa.Text(), server_default=""), *_ts()],
        "upload_jobs": [sa.Column("id", sa.Integer(), primary_key=True), sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False), sa.Column("channel_id", sa.Integer(), sa.ForeignKey("youtube_channels.id")), sa.Column("youtube_video_id", sa.String(100), server_default=""), sa.Column("status", sa.String(20), server_default="draft"), sa.Column("privacy", sa.String(20), server_default="private"), sa.Column("playlist_id", sa.String(100), server_default=""), sa.Column("error", sa.Text(), server_default=""), *_ts()],
        "scheduled_publications": [sa.Column("id", sa.Integer(), primary_key=True), sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False), sa.Column("upload_job_id", sa.Integer(), sa.ForeignKey("upload_jobs.id")), sa.Column("publish_at", sa.String(50), nullable=False), sa.Column("timezone", sa.String(50), server_default="UTC"), sa.Column("status", sa.String(50), server_default="scheduled"), *_ts()],
        "analytics": [sa.Column("id", sa.Integer(), primary_key=True), sa.Column("channel_id", sa.Integer(), sa.ForeignKey("youtube_channels.id")), sa.Column("video_id", sa.String(100), server_default=""), sa.Column("views", sa.Integer(), server_default="0"), sa.Column("likes", sa.Integer(), server_default="0"), sa.Column("comments", sa.Integer(), server_default="0"), sa.Column("watch_time_minutes", sa.Float(), server_default="0"), sa.Column("ctr", sa.Float(), server_default="0"), sa.Column("retention", sa.JSON(), server_default="[]"), *_ts()],
    }

def downgrade():
    for name in list(_pipeline_tables().keys()) + ["audit_logs", "notifications", "usage_records", "ai_providers", "projects", "oauth_connections", "youtube_channels", "api_credentials", "team_memberships", "teams", "users", "organizations"]:
        op.drop_table(name)
