"""Initial schema: datasets and features tables with PostGIS geometry.

Revision ID: 001
Revises:
Create Date: 2024-01-01 00:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geometry
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # PostGIS extension must already be present on the database
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    op.create_table(
        "datasets",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("source_format", sa.String(50), nullable=False),
        sa.Column("crs", sa.String(50), nullable=False),
        sa.Column("feature_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "features",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("dataset_id", sa.Integer(), nullable=False),
        sa.Column(
            "geom",
            Geometry("GEOMETRY", srid=4326),
            nullable=False,
        ),
        sa.Column(
            "properties",
            JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column(
            "import_date",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_features_dataset_id", "features", ["dataset_id"], unique=False
    )
    op.create_index(
        "ix_features_import_date", "features", ["import_date"], unique=False
    )
    # GIST spatial index for geometry queries
    op.execute(
        "CREATE INDEX ix_features_geom_gist ON features USING GIST (geom)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_features_geom_gist")
    op.drop_index("ix_features_import_date", table_name="features")
    op.drop_index("ix_features_dataset_id", table_name="features")
    op.drop_table("features")
    op.drop_table("datasets")
