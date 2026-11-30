"""Add customer feedback table."""

from alembic import op
import sqlalchemy as sa


revision = "7f39c2a1b640"
down_revision = "4d82a1c7e950"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "customer_feedback",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_name", sa.String(length=120), nullable=True),
        sa.Column("customer_email", sa.String(length=150), nullable=True),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("comments", sa.Text(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=20),
            nullable=False,
            server_default="new"
        ),
        sa.Column(
            "reviewed_by",
            sa.Integer(),
            sa.ForeignKey("users.id"),
            nullable=True
        ),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_index(
        "ix_customer_feedback_status",
        "customer_feedback",
        ["status"]
    )


def downgrade():
    op.drop_index(
        "ix_customer_feedback_status",
        table_name="customer_feedback"
    )
    op.drop_table("customer_feedback")