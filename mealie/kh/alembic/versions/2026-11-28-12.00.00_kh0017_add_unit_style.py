"""KH: how a person wants units shown in recipes (short, long, or as stored per unit).

Revision ID: kh0017
Revises: kh0016
Create Date: 2026-11-28 12:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "kh0017"
down_revision: str | None = "kh0016"
branch_labels: str | tuple[str, ...] | None = None
depends_on: str | tuple[str, ...] | None = None


def upgrade():
    """Adds the column empty: no choice yet means units show as stored per unit, as before."""
    with op.batch_alter_table("kh_user_navigation") as batch_op:
        batch_op.add_column(sa.Column("units", sa.String(length=10), nullable=True))


def downgrade():
    """Drops the column again."""
    with op.batch_alter_table("kh_user_navigation") as batch_op:
        batch_op.drop_column("units")
