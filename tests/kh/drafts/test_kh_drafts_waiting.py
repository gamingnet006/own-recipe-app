"""KH: tests for drafts that wait for AI quota (D98): a used-up quota or no reachable provider makes a draft wait
instead of failing, it names when the first provider is free again, and it is recognized again on its own then."""

from datetime import timedelta

import sqlalchemy as sa
from fastapi.testclient import TestClient

from mealie.core.exceptions import RateLimitError
from mealie.db.models._model_utils.datetime import get_utc_now
from mealie.kh.ai.state import save_state
from mealie.kh.drafts import waiting
from mealie.kh.drafts.models import KhDraft
from mealie.kh.features.settings import get_kh_settings
from mealie.schema.group.ai_providers import AIProviderCreate
from tests.kh.drafts.helpers import DRAFTS, get_draft, post_draft
from tests.utils.fixture_schemas import TestUser

TEXT = "Pfannkuchen\n\n200 g Mehl\n2 Eier\n\nAlles verrühren und ausbacken."


def waiting_draft(api_client: TestClient, user: TestUser, fake_ai) -> dict:
    """A draft whose recognition met a used-up quota."""
    fake_ai(RateLimitError())
    draft_id = post_draft(api_client, user, data={"text": TEXT}).json()["id"]
    return get_draft(api_client, user, draft_id).json()


def move_due(user: TestUser, draft_id: str) -> None:
    """Lets the draft's wait end now."""
    session = user.repos.session
    session.execute(
        sa.update(KhDraft).where(KhDraft.id == draft_id).values(retry_at=get_utc_now() - timedelta(minutes=1))
    )
    session.commit()


def test_a_used_up_quota_makes_the_draft_wait(api_client: TestClient, unique_user: TestUser, fake_ai):
    before = get_utc_now()
    draft = waiting_draft(api_client, unique_user, fake_ai)
    assert (draft["status"], draft["error"]) == ("waiting", "quota_exceeded")
    # no provider names a time, so it tries again after KH_DRAFT_RETRY_MINUTES
    assert draft["retryAt"] is not None
    minutes = get_kh_settings().draft_retry_minutes
    stored = unique_user.repos.session.get(KhDraft, draft["id"]).retry_at
    assert before + timedelta(minutes=minutes - 1) < stored <= get_utc_now() + timedelta(minutes=minutes)


def test_it_waits_until_the_first_provider_is_free(unique_user: TestUser):
    session = unique_user.repos.session
    now = get_utc_now()
    created = [
        unique_user.repos.group_ai_providers.create(AIProviderCreate(name=name, model="m", api_key="k"))
        for name in ("Früh", "Spät")
    ]
    try:
        save_state(session, created[0].id, status="quota", paused_until=now + timedelta(hours=2))
        save_state(session, created[1].id, status="quota", paused_until=now + timedelta(hours=9))
        assert waiting.resume_time(session, unique_user.group_id, now) == now + timedelta(hours=2)
    finally:
        for provider in created:
            unique_user.repos.group_ai_providers.delete(provider.id)


def test_waiting_drafts_go_on_by_themselves(api_client: TestClient, unique_user: TestUser, fake_ai):
    draft = waiting_draft(api_client, unique_user, fake_ai)
    fake_ai("recipe.json")
    waiting.resume_waiting()  # not due yet: nothing happens
    assert get_draft(api_client, unique_user, draft["id"]).json()["status"] == "waiting"
    move_due(unique_user, draft["id"])
    waiting.resume_waiting()
    again = get_draft(api_client, unique_user, draft["id"]).json()
    assert (again["status"], again["error"], again["retryAt"]) == ("ready", None, None)


def test_still_no_quota_waits_again(api_client: TestClient, unique_user: TestUser, fake_ai):
    draft = waiting_draft(api_client, unique_user, fake_ai)
    move_due(unique_user, draft["id"])
    waiting.resume_waiting()  # fake_ai still raises RateLimitError
    again = get_draft(api_client, unique_user, draft["id"]).json()
    assert again["status"] == "waiting"
    assert unique_user.repos.session.get(KhDraft, draft["id"]).retry_at > get_utc_now()


def test_a_waiting_draft_can_be_tried_now_or_discarded(api_client: TestClient, unique_user: TestUser, fake_ai):
    draft = waiting_draft(api_client, unique_user, fake_ai)
    fake_ai("recipe.json")
    assert api_client.post(f"{DRAFTS}/{draft['id']}/retry", headers=unique_user.token).status_code == 200
    assert get_draft(api_client, unique_user, draft["id"]).json()["status"] == "ready"
    other = waiting_draft(api_client, unique_user, fake_ai)
    assert api_client.delete(f"{DRAFTS}/{other['id']}", headers=unique_user.token).status_code == 204
