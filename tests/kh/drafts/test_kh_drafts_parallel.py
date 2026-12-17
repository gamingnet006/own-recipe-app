"""KH: tests for the cap on concurrent recognitions (KH_DRAFT_MAX_PARALLEL): never more at once than allowed, all
of them finish, a failure frees its slot, and a queued draft is not taken for an interrupted one."""

import asyncio
from datetime import timedelta

import pytest
import sqlalchemy as sa

from mealie.db.models._model_utils.datetime import get_utc_now
from mealie.kh.drafts import recognize
from mealie.kh.drafts.models import KhDraft
from mealie.kh.drafts.schemas import DraftStatus
from mealie.kh.features.settings import get_kh_settings


@pytest.fixture
def limit_one(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = get_kh_settings().model_copy(update={"draft_max_parallel": 1})
    monkeypatch.setattr(recognize, "get_kh_settings", lambda: settings)


async def run_two(work) -> None:
    # the fake recognition only counts plain numbers as draft ids
    await asyncio.gather(*(recognize.recognize(n, user=None, household=None, translator=None) for n in (1, 2)))  # type: ignore[arg-type]


def test_never_more_recognitions_than_the_limit_and_all_finish(limit_one, monkeypatch):
    running, peak, done = 0, 0, []

    async def fake(draft_id, **kwargs):
        nonlocal running, peak
        running += 1
        peak = max(peak, running)
        await asyncio.sleep(0.05)
        running -= 1
        done.append(draft_id)
        return []  # no other dishes split off (D110)

    monkeypatch.setattr(recognize, "_recognize", fake)
    asyncio.run(run_two(fake))
    assert peak == 1 and sorted(done) == [1, 2]


def test_a_failing_recognition_frees_its_slot(limit_one, monkeypatch):
    done = []

    async def fake(draft_id, **kwargs):
        if draft_id == 1:
            raise RuntimeError("boom")
        done.append(draft_id)
        return []

    monkeypatch.setattr(recognize, "_recognize", fake)

    async def both():
        return await asyncio.gather(
            *(recognize.recognize(n, user=None, household=None, translator=None) for n in (1, 2)),
            return_exceptions=True,
        )

    results = asyncio.run(both())
    assert isinstance(results[0], RuntimeError) and done == [2]


def test_a_queued_draft_is_refreshed_so_it_is_not_interrupted(limit_one, session, unique_user, monkeypatch):
    from mealie.kh.drafts.repository import drafts_repo

    draft = drafts_repo(session, unique_user.group_id, unique_user.household_id).create(
        {
            "group_id": unique_user.group_id,
            "household_id": unique_user.household_id,
            "user_id": unique_user.user_id,
            "status": DraftStatus.working,
            "source_type": "text",
            "source_text": "Rezept",
        }
    )
    old = get_utc_now() - timedelta(hours=1)
    session.execute(sa.update(KhDraft).values(update_at=old))
    session.commit()
    monkeypatch.setattr(recognize, "queue_beat_seconds", lambda: 0.05)
    seen = []

    async def fake(draft_id, **kwargs):
        session.expire_all()
        seen.append(session.get(KhDraft, draft_id).update_at)
        return []

    monkeypatch.setattr(recognize, "_recognize", fake)

    async def wait_in_queue():
        async with recognize.recognition_slot(draft.id):  # the slot is taken, the draft has to wait
            task = asyncio.create_task(recognize.recognize(draft.id, user=None, household=None, translator=None))
            await asyncio.sleep(0.3)
            assert not seen  # still queued
        await task

    asyncio.run(wait_in_queue())
    assert seen and seen[0] > old
