"""Mark real store inventory separately from the assistant's sample catalog.

Revision ID: 0004_storefront_orders
Revises: 0003_store_management
"""
from alembic import op
import sqlalchemy as sa

revision = "0004_storefront_orders"
down_revision = "0003_store_management"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Existing academic catalog rows remain browsable for recommendations but
    # cannot be sold until the owner marks them as store inventory.
    op.add_column("products", sa.Column("is_store_item", sa.Boolean(), server_default=sa.false(), nullable=False))


def downgrade() -> None:
    op.drop_column("products", "is_store_item")
