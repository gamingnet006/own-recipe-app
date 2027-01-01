"""KH: switching households (D52): a person's accounts, creating a linked account, and copying the primary
account's permissions before a switch."""

import secrets
from datetime import UTC, datetime, timedelta

import sqlalchemy as sa
from fastapi import HTTPException, status
from pydantic import UUID4
from sqlalchemy.orm import Session

from mealie.core.security import security
from mealie.db.models.household import Household
from mealie.db.models.users.users import User
from mealie.kh.accounts.models import KhAccountLink, primary_id_of
from mealie.kh.accounts.schemas import AccountOut, PersonOut
from mealie.kh.allergens.models import KhUserAllergies
from mealie.kh.i18n.locale import Locale
from mealie.kh.i18n.messages import say
from mealie.kh.notifications.service import delete_user_notifications
from mealie.kh.onboarding.models import KhUserOnboarding
from mealie.repos.all_repositories import AllRepositories
from mealie.routes.users._helpers import permission_attrs
from mealie.schema.user.user import UserIn


def person_users(session: Session, primary_id: UUID4) -> list[User]:
    """All accounts of the person, the primary one first."""
    linked = sa.select(KhAccountLink.user_id).where(KhAccountLink.primary_user_id == primary_id)
    users = session.execute(sa.select(User).where(sa.or_(User.id == primary_id, User.id.in_(linked)))).scalars().all()
    return sorted(users, key=lambda user: user.id != primary_id)


def _account(user: User, current_id: UUID4 | None = None) -> AccountOut:
    return AccountOut(
        user_id=user.id,
        full_name=user.full_name or "",
        household_id=user.household_id,
        household=user.household.name,
        group=user.group.name,
        group_slug=user.group.slug,
        current=user.id == current_id,
    )


def person_of(session: Session, user_id: UUID4) -> list[User]:
    """All accounts of the person USER_ID belongs to, the primary one first (just USER_ID's account for most)."""
    return person_users(session, primary_id_of(session, user_id))


def accounts_of(session: Session, user_id: UUID4) -> list[AccountOut]:
    """The accounts of USER's person; empty when the person has only one, which hides the switch."""
    users = person_of(session, user_id)
    return [_account(user, user_id) for user in users] if len(users) > 1 else []


def all_people(session: Session) -> list[PersonOut]:
    """Every person (every account that is not linked) with all their accounts, for the admin page."""
    linked = sa.select(KhAccountLink.user_id)
    primaries = session.execute(sa.select(User).where(User.id.not_in(linked)).order_by(User.full_name)).scalars()
    return [
        PersonOut(
            user_id=p.id, full_name=p.full_name or "", accounts=[_account(u) for u in person_users(session, p.id)]
        )
        for p in primaries
    ]


def _cut_off(session: Session, user: User) -> None:
    """Shuts an account that is no longer linked: neither copied rights, nor an open session, a shortcut's API token or
    a device's push messages outlive the link. Commits."""
    for name in permission_attrs:
        setattr(user, name, False)
    user.tokens.clear()
    # a session's time is whole seconds, so the next one ends those of this second too
    user.tokens_valid_after = datetime.now(UTC).replace(microsecond=0) + timedelta(seconds=1)
    delete_user_notifications(session, user.id)


def sync_linked_rights(session: Session, primary_id: UUID4) -> None:
    """Copies the primary's permissions onto all its linked accounts, so they are the same in every household; runs
    when the admin or the household's manager changes the primary, and before a switch. Does nothing for an account that
    is no primary. Commits."""
    users = person_users(session, primary_id)
    for user in users[1:]:
        for name in permission_attrs:
            setattr(user, name, getattr(users[0], name))
    session.commit()


def delete_links(session: Session, user_id: UUID4) -> None:
    """Deletes the links a deleted user is part of, on either side, and shuts the accounts that were linked to it;
    SQLite in Mealie checks no foreign keys, so the cascade is not enough. Commits."""
    for user in person_users(session, user_id):
        if user.id != user_id:
            _cut_off(session, user)
    session.execute(
        sa.delete(KhAccountLink).where(
            sa.or_(KhAccountLink.user_id == user_id, KhAccountLink.primary_user_id == user_id)
        )
    )
    session.commit()


def _free_username(session: Session, base: str) -> str:
    """BASE, or BASE-2, BASE-3 ... the first that is not taken."""
    taken = set(session.execute(sa.select(User.username).where(User.username.like(f"{base}%"))).scalars())
    return next(name for name in (base, *(f"{base}-{n}" for n in range(2, len(taken) + 3))) if name not in taken)


def link_account(repos: AllRepositories, primary_id: UUID4, household_id: UUID4, locale: Locale) -> AccountOut:
    """Creates the person's account in HOUSEHOLD with the primary's permissions and allergies (and whether these were
    asked for already), and links it. A refusal is in LOCALE, here and below."""
    session = repos.session
    primary = session.get(User, primary_id)
    household = session.get(Household, household_id)
    if primary is None or household is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, say("link_missing", locale))
    if primary_id_of(session, primary_id) != primary_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, say("link_of_linked", locale))
    if any(user.household_id == household_id for user in person_users(session, primary_id)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, say("link_exists", locale))

    # The e-mail is only a placeholder for the unique column: nobody can sign in with the random password
    created = repos.users.create(
        UserIn(
            username=_free_username(session, f"{primary.username}-{household.slug}"),
            full_name=f"{primary.full_name} ({household.name})",
            email=f"{secrets.token_hex(8)}@linked-account.invalid",
            password=security.hash_password(secrets.token_urlsafe(32)),
            group=household.group.name,
            household=household.name,
            **{name: getattr(primary, name) for name in permission_attrs},
        ).model_dump()  # validated as UserIn, handed over as a dict like Mealie's own sign-in providers do
    )
    session.add(KhAccountLink(session=session, primary_user_id=primary_id, user_id=created.id))
    allergies = session.execute(
        sa.select(KhUserAllergies).where(KhUserAllergies.user_id == primary_id)
    ).scalar_one_or_none()
    if allergies is not None:
        session.add(KhUserAllergies(session=session, user_id=created.id, allergens=list(allergies.allergens)))
    asked = sa.select(KhUserOnboarding.intolerances_asked).where(KhUserOnboarding.user_id == primary_id)
    if session.execute(asked).scalar_one_or_none():
        session.add(KhUserOnboarding(session=session, user_id=created.id, intolerances_asked=True))
    session.commit()
    return _account(session.get(User, created.id))  # type: ignore[arg-type]


def unlink_account(session: Session, user_id: UUID4, locale: Locale) -> None:
    """Dissolves the link and shuts the account; the account and its recipes stay."""
    link = session.execute(sa.select(KhAccountLink).where(KhAccountLink.user_id == user_id)).scalar_one_or_none()
    if link is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, say("not_linked", locale))
    session.delete(link)
    _cut_off(session, session.get(User, user_id))  # type: ignore[arg-type]


def prepare_switch(session: Session, current_id: UUID4, target_id: UUID4, locale: Locale) -> None:
    """Checks that TARGET belongs to the current account's person (404 otherwise, which does not reveal whether the
    account exists) and copies the primary's permissions onto it, so they stay the same in every household."""
    primary_id = primary_id_of(session, current_id)
    users = {user.id: user for user in person_users(session, primary_id)}
    if target_id not in users:
        raise HTTPException(status.HTTP_404_NOT_FOUND, say("account_missing", locale))
    sync_linked_rights(session, primary_id)
