"""Add audit logs table."""

from alembic import op
import sqlalchemy as sa


revision = "6b4f2c9d1e73"
down_revision = "29a1edfe89d1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id"),
            nullable=True
        ),
        sa.Column("username", sa.String(length=80), nullable=False),
        sa.Column("role", sa.String(length=50), nullable=False),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(length=45), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False
        ),
    )

    op.create_index(
        "ix_audit_logs_created_at",
        "audit_logs",
        ["created_at"]
    )


def downgrade():
    op.drop_index(
        "ix_audit_logs_created_at",
        table_name="audit_logs"
    )
    op.drop_table("audit_logs")