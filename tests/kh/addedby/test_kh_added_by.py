"""KH: tests for the name behind a recipe's name: who handed in its draft (not who saved it), else the recipe's owner;
the first name, or the full one when two people share it; only the own group's recipes."""

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from mealie.db.models.users.users import User
from tests.kh.drafts.conftest import fake_ai  # noqa: F401
from tests.kh.drafts.helpers import DRAFTS, post_draft
from tests.utils import api_routes
from tests.utils.factories import random_string
from tests.utils.fixture_schemas import TestUser

ADDED_BY = "/api/kh/recipes/added-by"


def rename(session: Session, user: TestUser, full_name: str) -> None:
    """Gives the person another full name."""
    session.execute(sa.update(User).where(User.id == user.user_id).values(full_name=full_name))
    session.commit()


def make_recipe(api_client: TestClient, user: TestUser) -> str:
    """The id of a new recipe that did not come from a draft."""
    slug = api_client.post(api_routes.recipes, json={"name": random_string()}, headers=user.token).json()
    return api_client.get(api_routes.recipes_slug(slug), headers=user.token).json()["id"]


def names(api_client: TestClient, user: TestUser) -> dict[str, str]:
    """What the cards ask for: the name to each recipe's id."""
    response = api_client.get(ADDED_BY, headers=user.token)
    assert response.status_code == 200
    return response.json()


@pytest.fixture
def anna_and_bernd(session: Session, user_tuple: list[TestUser]) -> list[TestUser]:
    """Two people of one household."""
    for user, name in zip(user_tuple, ("Anna Beispiel", "Bernd Beispiel"), strict=True):
        rename(session, user, name)
    return user_tuple


def test_who_handed_in_the_draft_counts_not_who_saved_it(
    api_client: TestClient,
    anna_and_bernd: list[TestUser],
    fake_ai,  # noqa: F811
):
    anna, bernd = anna_and_bernd
    fake_ai("recipe.json")
    draft = post_draft(api_client, anna, data={"text": "Annas Kuchen: 200 g Mehl und 3 Eier verrühren."}).json()
    slug = api_client.post(f"{DRAFTS}/{draft['id']}/approve", json={"force": True}, headers=bernd.token).json()["slug"]
    recipe = api_client.get(api_routes.recipes_slug(slug), headers=bernd.token).json()
    assert recipe["userId"] == str(bernd.user_id)  # the owner stays who saved it: rights hang on that
    assert names(api_client, bernd)[recipe["id"]] == "Anna"


def test_a_recipe_without_a_draft_names_its_owner(api_client: TestClient, anna_and_bernd: list[TestUser]):
    anna, bernd = anna_and_bernd
    recipe_id = make_recipe(api_client, bernd)
    assert names(api_client, anna)[recipe_id] == "Bernd"


def test_people_who_share_a_first_name_are_told_apart(
    api_client: TestClient, session: Session, anna_and_bernd: list[TestUser]
):
    anna, bernd = anna_and_bernd
    rename(session, bernd, "Anna Muster")
    recipe_id = make_recipe(api_client, bernd)
    assert names(api_client, anna)[recipe_id] == "Anna Muster"


def test_without_a_full_name_the_user_name_counts(
    api_client: TestClient, session: Session, anna_and_bernd: list[TestUser]
):
    anna, _ = anna_and_bernd
    rename(session, anna, " ")
    recipe_id = make_recipe(api_client, anna)
    assert names(api_client, anna)[recipe_id] == anna.username


def test_other_groups_recipes_stay_out(api_client: TestClient, anna_and_bernd: list[TestUser], g2_user: TestUser):
    recipe_id = make_recipe(api_client, g2_user)
    assert recipe_id in names(api_client, g2_user)
    assert recipe_id not in names(api_client, anna_and_bernd[0])


def test_needs_a_signed_in_user(api_client: TestClient):
    assert api_client.get(ADDED_BY).status_code == 401
