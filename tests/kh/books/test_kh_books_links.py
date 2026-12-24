"""KH: the QR codes in printed recipes (D115): one lasting link per recipe, and the page a scan opens for visitors and
for the family, with share links on and off."""

from collections.abc import Generator
from uuid import uuid4

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient

from mealie.kh.addons.models import KhHouseholdAddons
from mealie.kh.addons.schemas import AddonFlags
from mealie.kh.addons.service import save_flags
from mealie.kh.features.settings import get_kh_settings
from tests.kh.books.test_kh_books_routes import KH, new_recipe
from tests.utils import api_routes, random_string
from tests.utils.fixture_schemas import TestUser


@pytest.fixture
def guest(api_client: TestClient) -> TestClient:
    """A phone nobody signed in on: the shared test client keeps the cookies of every login."""
    return TestClient(api_client.app, follow_redirects=False)


@pytest.fixture
def share_links(monkeypatch: pytest.MonkeyPatch, unique_user: TestUser) -> Generator:
    """Sets the host's and the household's share-link switch for one test."""
    session, household_id = unique_user.repos.session, unique_user.household_id

    def switch(host: bool, household: bool) -> None:
        monkeypatch.setattr(get_kh_settings(), "share_links", host)
        save_flags(session, household_id, AddonFlags(share_links=household))

    yield switch
    session.execute(sa.delete(KhHouseholdAddons).where(KhHouseholdAddons.household_id == household_id))
    session.commit()


def links(api_client: TestClient, user: TestUser, *slugs: str) -> dict[str, str]:
    """The lasting links of the recipes SLUGS, as the book editor asks for them."""
    response = api_client.post(f"{KH}/print/links", json={"slugs": slugs}, headers=user.token)
    assert response.status_code == 200
    return response.json()


def rename(api_client: TestClient, user: TestUser, slug: str) -> str:
    """Gives the recipe SLUG another name, as the editor does; returns its new slug."""
    recipe = api_client.get(api_routes.recipes_slug(slug), headers=user.token).json() | {"name": random_string()}
    return api_client.put(api_routes.recipes_slug(slug), json=recipe, headers=user.token).json()["slug"]


def scan(guest: TestClient, token: str, language: str = "de-DE", user: TestUser | None = None):
    """What the phone gets for the code TOKEN, signed in as USER or not at all."""
    return guest.get(f"{KH}/print/r/{token}", headers={"Accept-Language": language, **(user.token if user else {})})


def home(user: TestUser) -> str:
    """Where the pages of USER's group start."""
    return f"/g/{user.repos.groups.get_by_slug_or_id(user.group_id).slug}"


def test_a_recipe_keeps_its_link(api_client: TestClient, unique_user: TestUser, g2_user: TestUser, guest: TestClient):
    slug, foreign = new_recipe(api_client, unique_user), new_recipe(api_client, g2_user)
    first = links(api_client, unique_user, slug, foreign, "gibt-es-nicht")
    assert list(first) == [slug]
    assert links(api_client, unique_user, slug) == first  # printed again, the same code
    assert guest.post(f"{KH}/print/links", json={"slugs": [slug]}).status_code == 401


def test_a_share_link_that_ends_is_not_printed(api_client: TestClient, unique_user: TestUser):
    slug = new_recipe(api_client, unique_user)
    recipe = api_client.get(api_routes.recipes_slug(slug), headers=unique_user.token).json()
    shared = api_client.post(api_routes.shared_recipes, json={"recipeId": recipe["id"]}, headers=unique_user.token)
    assert links(api_client, unique_user, slug)[slug] != shared.json()["id"]


def test_a_visitor_who_scans_gets_the_page_without_a_login(
    api_client: TestClient, unique_user: TestUser, g2_user: TestUser, guest: TestClient, share_links
):
    """Another group's account is a visitor too, and the code still opens the recipe after it got another name."""
    share_links(host=True, household=True)
    slug = new_recipe(api_client, unique_user)
    token = links(api_client, unique_user, slug)[slug]
    rename(api_client, unique_user, slug)
    for user in (None, g2_user):
        response = scan(guest, token, user=user)
        assert response.status_code == 307
        assert response.headers["location"] == f"{home(unique_user)}/shared/r/{token}"


def test_the_family_who_scans_gets_its_own_recipe_page(
    api_client: TestClient, unique_user: TestUser, guest: TestClient, share_links
):
    """With everything a visitor lacks: editing, comments, the shopping list."""
    share_links(host=True, household=True)
    slug = new_recipe(api_client, unique_user)
    token = links(api_client, unique_user, slug)[slug]
    slug = rename(api_client, unique_user, slug)
    response = scan(guest, token, user=unique_user)
    assert response.status_code == 307
    assert response.headers["location"] == f"{home(unique_user)}/r/{slug}"


@pytest.mark.parametrize(("host", "household"), [(False, True), (True, False)])
def test_without_share_links_a_scan_leads_to_the_recipe_page(
    api_client: TestClient, unique_user: TestUser, guest: TestClient, share_links, host: bool, household: bool
):
    """The page asks for the login; the scan itself tells a stranger nothing."""
    share_links(host=host, household=household)
    slug = new_recipe(api_client, unique_user)
    response = scan(guest, links(api_client, unique_user, slug)[slug])
    assert response.status_code == 307
    assert response.headers["location"] == f"{home(unique_user)}/r/{slug}"
    assert response.content == b""


def test_a_code_without_its_recipe_says_so(
    api_client: TestClient, unique_user: TestUser, guest: TestClient, share_links
):
    share_links(host=True, household=True)
    revoked, deleted = new_recipe(api_client, unique_user), new_recipe(api_client, unique_user)
    codes = links(api_client, unique_user, revoked, deleted)
    api_client.delete(api_routes.shared_recipes_item_id(codes[revoked]), headers=unique_user.token)
    api_client.delete(api_routes.recipes_slug(deleted), headers=unique_user.token)
    for token in (codes[revoked], codes[deleted], str(uuid4())):
        german, english = scan(guest, token), scan(guest, token, "en-US")
        assert german.status_code == english.status_code == 404
        assert german.headers["content-type"].startswith("text/html")
        assert "Dieses Rezept gibt es nicht mehr" in german.text
        assert "This recipe no longer exists" in english.text
