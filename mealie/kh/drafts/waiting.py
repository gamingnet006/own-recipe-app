"""KH: drafts that wait for AI quota (D98). When every provider of the priority list is used up or unreachable, a
draft waits instead of failing, names when it goes on, and the scheduler recognizes it again from then on."""

import asyncio
from datetime import datetime, timedelta

import sqlalchemy as sa
from pydantic import UUID4
from sqlalchemy.orm import Session

from mealie.db.db_setup import session_context
from mealie.db.models._model_utils.datetime import get_utc_now
from mealie.db.models.group.ai_providers import AIProvider, AIProviderSettings
from mealie.kh.ai.state import load_states
from mealie.kh.drafts.models import KhDraft
from mealie.kh.drafts.schemas import DraftError, DraftStatus
from mealie.kh.features.settings import get_kh_settings
from mealie.kh.i18n.locale import person_locale
from mealie.lang.providers import get_locale_provider
from mealie.repos.all_repositories import get_repositories

WAIT_CODES = (DraftError.quota_exceeded, DraftError.ai_unavailable)  # failures that end on their own


def resume_time(session: Session, group_id: UUID4, now: datetime) -> datetime:
    """When the group's first AI provider is free again: the earliest end of a quota pause, or KH_DRAFT_RETRY_MINUTES
    from now when a provider names no time (unreachable, or none set up)."""
    provider_ids = list(
        session.execute(
            sa.select(AIProvider.id)
            .join(AIProviderSettings, AIProvider.settings_id == AIProviderSettings.id)
            .where(AIProviderSettings.group_id == group_id)
        ).scalars()
    )
    states = load_states(session, provider_ids)
    paused = [state.paused_until for state in states.values() if state.paused_until and state.paused_until > now]
    later = now + timedelta(minutes=get_kh_settings().draft_retry_minutes)
    return min(paused) if paused and len(paused) == len(states) else min([*paused, later])


def _claim(session: Session, now: datetime) -> dict[tuple, list[UUID4]]:
    """Sets every waiting draft whose time has come back to working, one conditional UPDATE each, so of two runs at
    once only one takes a draft; returns them by (user, group, household)."""
    due = session.execute(
        sa.select(KhDraft.id, KhDraft.user_id, KhDraft.group_id, KhDraft.household_id).where(
            KhDraft.status == DraftStatus.waiting, KhDraft.retry_at <= now
        )
    ).all()
    claimed: dict[tuple, list[UUID4]] = {}
    for row in due:
        taken = session.execute(
            sa.update(KhDraft)
            .where(KhDraft.id == row.id, KhDraft.status == DraftStatus.waiting)
            .values(status=DraftStatus.working, error=None, retry_at=None, update_at=now)
        )
        if taken.rowcount:  # type: ignore[attr-defined]
            claimed.setdefault((row.user_id, row.group_id, row.household_id), []).append(row.id)
    session.commit()
    return claimed


def resume_waiting() -> None:
    """The scheduler's job (every 5 minutes): recognizes the waiting drafts whose time has come, one after the other
    per person; a draft that meets a used-up quota again simply waits again. A draft whose person is gone fails."""
    from mealie.kh.drafts.recognize import recognize_all  # recognize imports this module for WAIT_CODES

    jobs = []
    with session_context() as session:
        for (user_id, group_id, household_id), ids in _claim(session, get_utc_now()).items():
            repos = get_repositories(session, group_id=group_id, household_id=household_id)
            user = repos.users.get_one(user_id) if user_id else None
            household = repos.households.get_one(household_id)
            if user is None or household is None:
                session.execute(
                    sa.update(KhDraft)
                    .where(KhDraft.id.in_(ids))
                    .values(status=DraftStatus.failed, error=DraftError.ai_unavailable)
                )
                session.commit()
                continue
            translator = get_locale_provider(person_locale(session, user_id, None))
            jobs.append((ids, user, household, translator))
    for ids, user, household, translator in jobs:
        asyncio.run(recognize_all(ids, user=user, household=household, translator=translator))
