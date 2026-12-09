import sqlalchemy as sa
from alembic import op

revision = "001"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("token_hash", sa.String, nullable=False, unique=True),
    )
    op.create_table(
        "sources",
        sa.Column("id", sa.Integer, primary_key=True),
        *[
            sa.Column(name, sa.String, nullable=False)
            for name in ("url", "ats", "identifier")
        ],
        sa.Column("last_fetched", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("ats", "identifier"),
    )
    op.create_table(
        "user_sources",
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), primary_key=True),
        sa.Column(
            "source_id", sa.Integer, sa.ForeignKey("sources.id"), primary_key=True
        ),
    )
    op.create_table(
        "jobs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("source_id", sa.Integer, sa.ForeignKey("sources.id"), nullable=False),
        *[
            sa.Column(name, sa.String, nullable=False)
            for name in (
                "posting_id",
                "title",
                "location",
                "apply_url",
                "description",
                "content_hash",
                "status",
            )
        ],
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("source_id", "posting_id"),
    )


def downgrade() -> None:
    for table in ("jobs", "user_sources", "sources", "users"):
        op.drop_table(table)
