"""KH: reading and storing a person's own side menu (D58), simple view switch (D79) and bar at the bottom (D116)."""

import sqlalchemy as sa
from pydantic import UUID4
from sqlalchemy.orm import Session

from mealie.kh.accent import FOLLOW_INSTALLATION, known_accent
from mealie.kh.i18n.locale import known_locale
from mealie.kh.navigation.models import KhUserNavigation
from mealie.kh.navigation.schemas import NavigationSettings


def _row(session: Session, user_id: UUID4) -> KhUserNavigation | None:
    return session.execute(sa.select(KhUserNavigation).where(KhUserNavigation.user_id == user_id)).scalar_one_or_none()


def load_navigation(session: Session, user_id: UUID4) -> NavigationSettings:
    """The user's hidden entries and the other parts (nothing hidden, the switch off and no own choice if unset)."""
    row = _row(session, user_id)
    return NavigationSettings(
        hidden=list(row.hidden) if row else [],
        simple=bool(row and row.simple),
        locale=known_locale(row.locale if row else None),
        accent=known_accent(row.accent if row else None),
        units=row.units if row and row.units in ("short", "long") else None,  # type: ignore[arg-type]
        bar=row.bar if row else None,
    )


def save_navigation(
    session: Session,
    user_id: UUID4,
    hidden: list[str] | None = None,
    simple: bool | None = None,
    locale: str | None = None,
    accent: str | None = None,
    units: str | None = None,
    bar: list[str] | None = None,
) -> None:
    """Stores the given parts for the user (None keeps the stored part). Commits."""
    row = _row(session, user_id)
    if row is None:
        row = KhUserNavigation(session=session, user_id=user_id, hidden=[], simple=False)
        session.add(row)
    if hidden is not None:
        row.hidden = hidden
    if simple is not None:
        row.simple = simple
    if locale is not None:
        row.locale = locale
    if accent is not None:
        row.accent = None if accent == FOLLOW_INSTALLATION else accent
    if units is not None:
        row.units = None if units == "default" else units
    if bar is not None:
        row.bar = bar or None
    session.commit()


def delete_user_navigation(session: Session, user_id: UUID4) -> None:
    """Deletes a deleted user's row; SQLite in Mealie checks no foreign keys, so the cascade is not enough. Commits."""
    session.execute(sa.delete(KhUserNavigation).where(KhUserNavigation.user_id == user_id))
    session.commit()
