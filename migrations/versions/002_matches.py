import sqlalchemy as sa
from alembic import op

revision = "002"
down_revision = "001"


def upgrade() -> None:
    op.add_column("jobs", sa.Column("pay", sa.JSON))
    op.create_table(
        "profiles",
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("preferences", sa.JSON, nullable=False),
    )
    op.create_table(
        "matches",
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("job_id", sa.Integer, sa.ForeignKey("jobs.id"), primary_key=True),
        sa.Column("dimensions", sa.JSON, nullable=False),
        sa.Column("explanation", sa.JSON, nullable=False),
        sa.Column("total", sa.Float),
        sa.Column("disqualified", sa.Boolean, nullable=False),
        sa.Column("salary_state", sa.String, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("matches")
    op.drop_table("profiles")
    op.drop_column("jobs", "pay")
