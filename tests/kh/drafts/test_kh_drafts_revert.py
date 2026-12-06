"""KH: tests for taking an approval back (approve and edit, then leave without saving): the recipe goes, the draft is
ready again; refused once the recipe was changed, and for another household's draft."""

from typing import Any

from fastapi.testclient import TestClient

from tests.kh.drafts.conftest import fake_ai  # noqa: F401
from tests.kh.drafts.helpers import DRAFTS, get_draft
from tests.kh.drafts.test_kh_drafts_approve import approve, ready_draft
from tests.utils.fixture_schemas import TestUser


def revert(api_client: TestClient, user: TestUser, draft_id: str):
    """POST revert."""
    return api_client.post(f"{DRAFTS}/{draft_id}/revert", headers=user.token)


def approved(api_client: TestClient, user: TestUser, fake_ai) -> tuple[dict[str, Any], str]:  # noqa: F811
    """An approved draft and its recipe's slug."""
    draft = ready_draft(api_client, user, fake_ai)
    return draft, approve(api_client, user, draft["id"]).json()["slug"]


def test_revert_deletes_recipe_and_readies_draft(api_client: TestClient, unique_user: TestUser, fake_ai):  # noqa: F811
    draft, slug = approved(api_client, unique_user, fake_ai)
    response = revert(api_client, unique_user, draft["id"])
    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.json()["recipeId"] is None
    assert api_client.get(f"/api/recipes/{slug}", headers=unique_user.token).status_code == 404
    assert get_draft(api_client, unique_user, draft["id"]).json()["status"] == "ready"
    assert approve(api_client, unique_user, draft["id"]).status_code == 200  # can be approved again


def test_revert_refused_after_recipe_was_changed(api_client: TestClient, unique_user: TestUser, fake_ai):  # noqa: F811
    draft, slug = approved(api_client, unique_user, fake_ai)
    recipe = api_client.get(f"/api/recipes/{slug}", headers=unique_user.token).json()
    recipe["name"] = "E2E geändert"
    assert api_client.put(f"/api/recipes/{slug}", json=recipe, headers=unique_user.token).status_code == 200
    response = revert(api_client, unique_user, draft["id"])
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "recipe_changed"


def test_revert_refused_for_ready_draft(api_client: TestClient, unique_user: TestUser, fake_ai):  # noqa: F811
    draft = ready_draft(api_client, unique_user, fake_ai)
    assert revert(api_client, unique_user, draft["id"]).status_code == 409


def test_revert_refused_for_other_household(
    api_client: TestClient,
    unique_user: TestUser,
    h2_user: TestUser,
    fake_ai,  # noqa: F811
):
    draft, slug = approved(api_client, unique_user, fake_ai)
    assert revert(api_client, h2_user, draft["id"]).status_code == 404
    assert api_client.get(f"/api/recipes/{slug}", headers=unique_user.token).status_code == 200


def test_revert_by_someone_who_may_not_delete_the_recipe_changes_nothing(
    api_client: TestClient,
    user_tuple: list[TestUser],
    fake_ai,  # noqa: F811
):
    # the same household, but the recipe belongs to the one who approved it and only they (or an admin) may delete it
    owner, other = user_tuple
    draft, slug = approved(api_client, owner, fake_ai)
    response = revert(api_client, other, draft["id"])
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "not_revertible"
    assert api_client.get(f"/api/recipes/{slug}", headers=owner.token).status_code == 200
    assert get_draft(api_client, owner, draft["id"]).json()["status"] == "approved"
