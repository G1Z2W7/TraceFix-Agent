"""Create the order table."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "orders",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("sku", sa.String(64), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.CheckConstraint("length(trim(sku)) > 0", name="ck_orders_sku_not_blank"),
        sa.CheckConstraint("quantity > 0", name="ck_orders_quantity_positive"),
    )


def downgrade() -> None:
    op.drop_table("orders")
