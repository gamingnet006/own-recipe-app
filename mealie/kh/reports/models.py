"""KH: the table of problem reports and ideas (D97): what someone in the group reported, from which page, version and
device."""

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from mealie.db.models._model_base import BaseMixins, SqlAlchemyBase
from mealie.db.models._model_utils.auto_init import auto_init
from mealie.db.models._model_utils.guid import GUID


class KhBugReport(SqlAlchemyBase, BaseMixins):
    """One report; its time is created_at. The reporter's name is kept as text, so it outlives a deleted account."""

    __tablename__ = "kh_bug_reports"

    id: Mapped[GUID] = mapped_column(GUID, primary_key=True, default=GUID.generate)
    # CASCADE and SET NULL: Mealie deletes groups and users through the ORM, which does not know this table
    group_id: Mapped[GUID] = mapped_column(GUID, sa.ForeignKey("groups.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[GUID | None] = mapped_column(GUID, sa.ForeignKey("users.id", ondelete="SET NULL"), index=True)
    kind: Mapped[str] = mapped_column(sa.String, default="bug")  # "bug" or "idea"
    reporter: Mapped[str] = mapped_column(sa.String)
    text: Mapped[str] = mapped_column(sa.String)
    page: Mapped[str | None] = mapped_column(sa.String)
    version: Mapped[str] = mapped_column(sa.String)
    device: Mapped[str] = mapped_column(sa.String)
    has_photo: Mapped[bool] = mapped_column(sa.Boolean, default=False)
    done: Mapped[bool] = mapped_column(sa.Boolean, default=False)

    @auto_init()
    def __init__(self, **_) -> None:
        pass
