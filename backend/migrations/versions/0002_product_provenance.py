"""Add product image provenance and stable catalog identity.

Revision ID: 0002_product_provenance
Revises: 0001_initial_catalog
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_product_provenance"
down_revision = "0001_initial_catalog"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("products", sa.Column("image_alt", sa.String(length=240), nullable=True))
    op.add_column("products", sa.Column("source_url", sa.String(length=600), nullable=True))
    op.create_unique_constraint("uq_products_brand_name", "products", ["brand", "name"])


def downgrade() -> None:
    op.drop_constraint("uq_products_brand_name", "products", type_="unique")
    op.drop_column("products", "source_url")
    op.drop_column("products", "image_alt")
