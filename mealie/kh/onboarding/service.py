"""KH: accounts without e-mail (D53): placeholder addresses, the first-sign-in flag, mailed welcome and confirm links,
and the admin's "e-mail required" switch."""

import hashlib
import re
import secrets
from datetime import UTC, datetime, timedelta

import sqlalchemy as sa
from fastapi import HTTPException, status
from pydantic import UUID4
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from mealie.core.config import get_app_dirs, get_app_settings
from mealie.core.root_logger import get_logger
from mealie.core.security import hash_password
from mealie.db.models.users.users import User
from mealie.kh.accounts.models import primary_id_of
from mealie.kh.allergens.profile import save_allergies
from mealie.kh.features.settings import get_kh_settings
from mealie.kh.i18n.locale import DEFAULT_LOCALE, Locale, accept_language_locale, installation_locale
from mealie.kh.i18n.messages import say
from mealie.kh.onboarding.mails import send_account_mail
from mealie.kh.onboarding.models import KhAccountSettings, KhAccountToken, KhUserOnboarding
from mealie.kh.onboarding.news import NEWS_VERSION
from mealie.kh.onboarding.schemas import OnboardingStatus, WelcomeInfo
from mealie.kh.tags.starter import seed_all_groups

logger = get_logger()

PLACEHOLDER_DOMAIN = "no-email.invalid"
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 72  # bcrypt reads only 72 bytes; longer is refused, not silently cut (D101)
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def placeholder_email() -> str:
    """A unique address that stands for "no e-mail" in Mealie's required, unique e-mail column."""
    return f"{secrets.token_hex(8)}@{PLACEHOLDER_DOMAIN}"


def is_placeholder(email: str | None) -> bool:
    """True for D53 placeholders and D52 linked-account addresses: anything ending in .invalid."""
    return (email or "").strip().lower().endswith(".invalid")


def email_or_stored(session: Session, user_id: UUID4, email: str) -> str:
    """The submitted e-mail, or the stored one when it is blank, so an edit form that shows no address for a
    placeholder does not wipe it."""
    if email.strip():
        return email
    return session.execute(sa.select(User.email).where(User.id == user_id)).scalar_one_or_none() or email


def _onboarding_row(session: Session, user_id: UUID4) -> KhUserOnboarding | None:
    return session.execute(sa.select(KhUserOnboarding).where(KhUserOnboarding.user_id == user_id)).scalar_one_or_none()


def _row_for(session: Session, user_id: UUID4) -> KhUserOnboarding:
    """The user's onboarding row, created (not yet committed) when there is none."""
    row = _onboarding_row(session, user_id)
    if row is None:
        row = KhUserOnboarding(session=session, user_id=user_id, must_change_password=False)
        session.add(row)
    return row


def _save_row(session: Session, user_id: UUID4, **values: object) -> None:
    """Sets VALUES on the user's onboarding row and commits. Two requests at once (skipping the tour also marks the
    news as seen, D109) may both create a missing row; the one that loses tries again on the winner's row."""
    for attempt in range(2):
        row = _row_for(session, user_id)
        for name, value in values.items():
            setattr(row, name, value)
        try:
            session.commit()
            return
        except IntegrityError:
            session.rollback()
            if attempt:
                raise


def mark_new_user(session: Session, user_id: UUID4) -> None:
    """Makes the person choose their own password at the first sign-in."""
    _row_for(session, user_id).must_change_password = True
    session.commit()


def _end_first_step(row: KhUserOnboarding) -> None:
    """The person chose their own password and starts now: only what comes after today is news to them, however long
    the account waited (D69, D121)."""
    row.must_change_password = False
    row.news_seen = NEWS_VERSION


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def issue_token(session: Session, user_id: UUID4, kind: str, email: str) -> str:
    """Stores a new link token for the user (older ones of the same kind are dropped) and returns the raw token,
    which only ever travels in the mail."""
    session.execute(sa.delete(KhAccountToken).where(KhAccountToken.user_id == user_id, KhAccountToken.kind == kind))
    token = secrets.token_urlsafe(32)
    session.add(KhAccountToken(session=session, user_id=user_id, kind=kind, token_hash=_hash(token), email=email))
    session.commit()
    return token


def _link_invalid(locale: Locale) -> HTTPException:
    """The refusal of a link that is unknown, used or too old."""
    return HTTPException(status.HTTP_400_BAD_REQUEST, say("link_invalid", locale))


def use_token(session: Session, token: str, kind: str, locale: Locale) -> KhAccountToken:
    """The stored token for this link; 400 when unknown or older than the link lifetime. The caller deletes it. A
    refusal is in LOCALE, here and below."""
    row = session.execute(
        sa.select(KhAccountToken).where(KhAccountToken.token_hash == _hash(token), KhAccountToken.kind == kind)
    ).scalar_one_or_none()
    lifetime = timedelta(hours=get_kh_settings().account_link_hours)
    if row is None or datetime.now(UTC) - row.created_at > lifetime:
        raise _link_invalid(locale)
    return row


def _drop_tokens(session: Session, user_id: UUID4, kind: str) -> None:
    """Deletes the user's open links of KIND, so a mail that reached the wrong person cannot be used later."""
    session.execute(sa.delete(KhAccountToken).where(KhAccountToken.user_id == user_id, KhAccountToken.kind == kind))


def _welcome_token(session: Session, token: str, locale: Locale) -> KhAccountToken:
    """The welcome link's token while it still fits the account: the first password not yet chosen and the address
    the mail went to still the account's (400 otherwise, like an unknown link)."""
    row = use_token(session, token, "welcome", locale)
    onboarding = _onboarding_row(session, row.user_id)
    user = session.get(User, row.user_id)
    if user is None or onboarding is None or not onboarding.must_change_password or user.email != row.email:
        raise _link_invalid(locale)
    return row


def _email_required(session: Session) -> bool:
    return bool(session.execute(sa.select(KhAccountSettings.email_required)).scalars().first())


def status_of(session: Session, user: User) -> OnboardingStatus:
    """What the person still has to do. Without mail sending nobody is asked for an address. The tour and the news
    belong to the person, so every linked account shows the primary's (D121)."""
    row = _onboarding_row(session, user.id)
    primary_id = primary_id_of(session, user.id)
    linked = primary_id != user.id
    person = _onboarding_row(session, primary_id) if linked else row
    unverified = is_placeholder(user.email) or (row.verified_email if row else None) != user.email
    # admins are never asked: the one who turns the switch on must not be locked out by it
    needs_email = (
        _email_required(session) and get_app_settings().SMTP_ENABLE and not user.admin and not linked and unverified
    )
    pending = session.execute(
        sa.select(KhAccountToken.email).where(KhAccountToken.user_id == user.id, KhAccountToken.kind == "verify")
    ).scalar_one_or_none()
    return OnboardingStatus(
        must_change_password=bool(row and row.must_change_password),
        needs_email=needs_email,
        pending_email=pending,
        tour=bool(person and person.tour),
        news_seen=person.news_seen if person else None,
        intolerances_asked=bool(row and row.intolerances_asked),
    )


def _check_password(password: str, locale: Locale) -> str:
    if len(password.strip()) < MIN_PASSWORD_LENGTH:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, say("password_short", locale, count=MIN_PASSWORD_LENGTH))
    if len(password) > MAX_PASSWORD_LENGTH:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, say("password_long", locale, count=MAX_PASSWORD_LENGTH))
    return password


def _store_password(session: Session, user_id: UUID4, password: str, locale: Locale) -> None:
    """Hashes and saves the password; Mealie's update_password also ends every older session."""
    user = session.get(User, user_id)
    user.update_password(hash_password(_check_password(password, locale)))  # type: ignore[union-attr]


def set_own_password(session: Session, user: User, password: str, locale: Locale) -> None:
    """Lets a new person choose their password, once; 400 when nothing is required."""
    row = _onboarding_row(session, user.id)
    if row is None or not row.must_change_password:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, say("password_not_due", locale))
    _store_password(session, user.id, password, locale)
    _end_first_step(row)
    _drop_tokens(session, user.id, "welcome")
    session.commit()


def _refuse_while_cooling_down(session: Session, user_id: UUID4, locale: Locale) -> None:
    """429 (in LOCALE) when the user's open confirm link was made less than the cooldown ago."""
    cooldown = get_kh_settings().verify_mail_cooldown_seconds
    made = session.scalar(
        sa.select(sa.func.max(KhAccountToken.created_at)).where(
            KhAccountToken.user_id == user_id, KhAccountToken.kind == "verify"
        )
    )
    if made is not None and (datetime.now(UTC) - made).total_seconds() < cooldown:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, say("verify_cooldown", locale, seconds=cooldown))


def request_verification(session: Session, user: User, email: str, locale: Locale) -> None:
    """Mails a confirm link to the address; 400 for a bad address, 409 when another account has it, 429 while the
    last confirm mail is younger than the cooldown, 503 when the mail cannot be sent."""
    address = email.strip().lower()
    if not EMAIL_PATTERN.fullmatch(address) or is_placeholder(address):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, say("email_invalid", locale))
    if session.execute(sa.select(User.id).where(User.email == address, User.id != user.id)).first():
        raise HTTPException(status.HTTP_409_CONFLICT, say("email_taken", locale))
    if not get_app_settings().SMTP_ENABLE:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, say("mail_off", locale))
    _refuse_while_cooling_down(session, user.id, locale)
    token = issue_token(session, user.id, "verify", address)
    try:
        sent = send_account_mail("verify", address, token, locale)
    except Exception:
        logger.exception("failed to send the confirm e-mail")
        sent = False
    if not sent:
        _drop_tokens(session, user.id, "verify")
        session.commit()
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, say("mail_failed", locale))


def confirm_email(session: Session, token: str, locale: Locale) -> None:
    """Sets the account's e-mail to the confirmed address (409 when someone took it meanwhile)."""
    row = use_token(session, token, "verify", locale)
    if session.execute(sa.select(User.id).where(User.email == row.email, User.id != row.user_id)).first():
        raise HTTPException(status.HTTP_409_CONFLICT, say("email_taken", locale))
    session.get(User, row.user_id).email = row.email  # type: ignore[union-attr]
    _row_for(session, row.user_id).verified_email = row.email
    session.delete(row)
    session.commit()


def welcome_info(session: Session, token: str, locale: Locale) -> WelcomeInfo:
    """Username and name for the welcome page; the link stays valid."""
    user = session.get(User, _welcome_token(session, token, locale).user_id)
    return WelcomeInfo(username=user.username, full_name=user.full_name or "")  # type: ignore[union-attr]


def accept_welcome(session: Session, token: str, password: str, locale: Locale) -> None:
    """Sets the chosen password; following the link proves the address, so it counts as confirmed."""
    row = _welcome_token(session, token, locale)
    _store_password(session, row.user_id, password, locale)
    onboarding = _row_for(session, row.user_id)
    _end_first_step(onboarding)
    onboarding.verified_email = row.email
    session.delete(row)
    session.commit()


def after_admin_create(
    session: Session, user_id: UUID4, email: str, username: str, accept_language: str | None
) -> None:
    """Marks an admin-created account for its first sign-in and mails a welcome link when it has a real address and
    mail works; a failed mail is logged and never fails the creation."""
    mark_new_user(session, user_id)
    if is_placeholder(email) or not get_app_settings().SMTP_ENABLE:
        return
    try:
        token = issue_token(session, user_id, "welcome", email)
        # the new person has not chosen a language yet: the installation's, else the admin's browser's
        locale = installation_locale(session) or accept_language_locale(accept_language) or DEFAULT_LOCALE
        if not send_account_mail("welcome", email, token, locale, username):
            logger.error("the welcome e-mail was not accepted by the mail server")
    except Exception:
        logger.exception("failed to send the welcome e-mail")


def after_password_reset(session: Session, user_id: UUID4) -> None:
    """A reset through Mealie's link means the person chose a password, so the first-sign-in step is done."""
    row = _onboarding_row(session, user_id)
    if row is not None and row.must_change_password:
        _end_first_step(row)
    _drop_tokens(session, user_id, "welcome")
    session.commit()


def set_tour(session: Session, user_id: UUID4, tour: bool, locale: Locale = DEFAULT_LOCALE) -> None:
    """Sets or clears the first-sign-in tour of the user's person (D59); 404 for an unknown user. Commits."""
    if session.get(User, user_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, say("user_missing", locale))
    _save_row(session, primary_id_of(session, user_id), tour=tour)


def set_news_seen(session: Session, user_id: UUID4, version: str) -> None:
    """Remembers the newest "Neu in Kochheft" version the person has seen (D69). Commits."""
    _save_row(session, primary_id_of(session, user_id), news_seen=version)


def set_intolerances_asked(session: Session, user_id: UUID4) -> None:
    """Remembers that the person answered or skipped "Verträgst du etwas nicht?". Commits."""
    _save_row(session, user_id, intolerances_asked=True)


def set_intolerances_for(session: Session, user_id: UUID4, allergens: list[str], locale: Locale) -> None:
    """The admin's choice of what a new person does not tolerate (setup wizard); counts as asked. 404 for an unknown
    user. Commits."""
    if session.get(User, user_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, say("user_missing", locale))
    save_allergies(session, user_id, allergens)
    set_intolerances_asked(session, user_id)


def delete_user_rows(session: Session, user_id: UUID4) -> None:
    """Deletes a deleted user's onboarding row and tokens; SQLite in Mealie skips cascades. Commits."""
    session.execute(sa.delete(KhUserOnboarding).where(KhUserOnboarding.user_id == user_id))
    session.execute(sa.delete(KhAccountToken).where(KhAccountToken.user_id == user_id))
    session.commit()


def get_email_required(session: Session) -> bool:
    """The admin switch "e-mail required"."""
    return _email_required(session)


def save_account_settings(
    session: Session,
    email_required: bool | None = None,
    locale: str | None = None,
    accent: str | None = None,
    reader: Locale = DEFAULT_LOCALE,
) -> None:
    """Saves the given parts (None keeps the stored one); turning "e-mail required" on needs working mail,
    otherwise nobody could confirm an address (400, in the language of READER)."""
    if email_required and not get_app_settings().SMTP_ENABLE:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, say("mail_off", reader))
    row = session.execute(sa.select(KhAccountSettings)).scalars().first()
    if row is None:
        row = KhAccountSettings(session=session, email_required=False)
        session.add(row)
    if email_required is not None:
        row.email_required = email_required
    if locale is not None:
        row.locale = locale
    if accent is not None:
        row.accent = accent
    session.commit()
    if locale is not None:
        seed_all_groups(session, get_app_dirs().DATA_DIR)  # KH: the starter tags in the new language right away
