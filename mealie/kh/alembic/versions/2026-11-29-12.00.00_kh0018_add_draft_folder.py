"""KH: the Apple Notes folder a shared note came from, offered as the category in the review.

Revision ID: kh0018
Revises: kh0017
Create Date: 2026-11-29 12:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "kh0018"
down_revision: str | None = "kh0017"
branch_labels: str | tuple[str, ...] | None = None
depends_on: str | tuple[str, ...] | None = None


def upgrade():
    """Adds the column empty: drafts without a folder behave as before."""
    with op.batch_alter_table("kh_drafts") as batch_op:
        batch_op.add_column(sa.Column("folder", sa.String(), nullable=True))


def downgrade():
    """Drops the column again."""
    with op.batch_alter_table("kh_drafts") as batch_op:
        batch_op.drop_column("folder")
