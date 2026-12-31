"""KH: each person's own bar at the bottom of the phone (D116).

Revision ID: kh0023
Revises: kh0022
Create Date: 2026-12-31 18:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "kh0023"
down_revision: str | None = "kh0022"
branch_labels: str | tuple[str, ...] | None = None
depends_on: str | tuple[str, ...] | None = None


def upgrade():
    """Adds the column empty: everybody keeps the usual bar until they arrange their own."""
    with op.batch_alter_table("kh_user_navigation") as batch_op:
        batch_op.add_column(sa.Column("bar", sa.JSON(), nullable=True))


def downgrade():
    """Drops the column again."""
    with op.batch_alter_table("kh_user_navigation") as batch_op:
        batch_op.drop_column("bar")
