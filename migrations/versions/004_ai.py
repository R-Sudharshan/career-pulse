import sqlalchemy as sa
from alembic import op

revision = "004"
down_revision = "003"


def upgrade() -> None:
    op.create_table(
        "ai_settings",
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("provider", sa.String, nullable=False),
        sa.Column("model", sa.String, nullable=False),
        sa.Column("enabled", sa.Boolean, nullable=False),
        sa.Column("consent", sa.Boolean, nullable=False),
        sa.Column("encrypted_key", sa.Text),
    )
    op.create_table(
        "resumes",
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("filename", sa.String, nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.add_column("matches", sa.Column("ai", sa.JSON))
    op.add_column("matches", sa.Column("ai_hash", sa.String))
    op.add_column("matches", sa.Column("ai_attempted_at", sa.DateTime(timezone=True)))


def downgrade() -> None:
    op.drop_column("matches", "ai_attempted_at")
    op.drop_column("matches", "ai_hash")
    op.drop_column("matches", "ai")
    op.drop_table("resumes")
    op.drop_table("ai_settings")
