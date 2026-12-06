"""KH: what a working draft is doing and when that stage ends, for the progress bar.

Revision ID: kh0021
Revises: kh0020
Create Date: 2026-12-06 14:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

import mealie.db.migration_types

# revision identifiers, used by Alembic.
revision = "kh0021"
down_revision: str | None = "kh0020"
branch_labels: str | tuple[str, ...] | None = None
depends_on: str | tuple[str, ...] | None = None

NaiveDateTime = mealie.db.migration_types.NaiveDateTime


def upgrade():
    """Adds the columns empty: no draft is being recognized across the update."""
    with op.batch_alter_table("kh_drafts") as batch_op:
        batch_op.add_column(sa.Column("stage", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("stage_since", NaiveDateTime(), nullable=True))
        batch_op.add_column(sa.Column("stage_until", NaiveDateTime(), nullable=True))


def downgrade():
    """Drops the columns again."""
    with op.batch_alter_table("kh_drafts") as batch_op:
        batch_op.drop_column("stage_until")
        batch_op.drop_column("stage_since")
        batch_op.drop_column("stage")
