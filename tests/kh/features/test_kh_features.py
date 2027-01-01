"""KH: tests for the Mealie parts Kochheft hides (PLAN.md phase 1): share links stay off unless
KH_SHARE_LINKS=true, and new groups are private and show no Mealie announcements."""

import json
import re
from collections.abc import Generator
from io import BytesIO
from pathlib import Path
from uuid import UUID
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from mealie.core.config import get_app_dirs, get_app_settings
from mealie.kh.features.settings import DEFAULT_CLOCK_SHORTCUT_URL, DEFAULT_SHORTCUT_URLS, KhSettings, get_kh_settings
from mealie.routes import spa
from tests.kh.books.test_kh_books_routes import set_flag
from tests.kh.drafts.helpers import png
from tests.utils import api_routes
from tests.utils.factories import random_string
from tests.utils.fixture_schemas import TestUser


@pytest.fixture
def share_links(monkeypatch: pytest.MonkeyPatch):
    """Sets the switch for one test; Mealie's own tests run with share links on (tests/conftest.py)."""

    def switch(on: bool) -> None:
        monkeypatch.setattr(get_kh_settings(), "share_links", on)

    return switch


@pytest.fixture
def share_token(api_client: TestClient, unique_user: TestUser) -> Generator[str]:
    """A recipe with a share token, created the way Mealie's recipe download creates one."""
    response = api_client.post(api_routes.recipes, json={"name": random_string()}, headers=unique_user.token)
    assert response.status_code == 201
    recipe = unique_user.repos.recipes.get_one(response.json())
    assert recipe

    response = api_client.post(api_routes.shared_recipes, json={"recipeId": str(recipe.id)}, headers=unique_user.token)
    assert response.status_code == 201
    yield response.json()["id"]

    unique_user.repos.recipes.delete(recipe.slug)


def test_share_links_are_off_by_default(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("KH_SHARE_LINKS", raising=False)
    assert KhSettings().share_links is False


def test_features_report_the_switch(api_client: TestClient, share_links):
    for on in (False, True):
        share_links(on)
        response = api_client.get("/api/kh/features")
        assert response.status_code == 200
        assert response.json() == {
            "shareLinks": on,
            "noticePollMinutes": 5,
            "sourceUrl": get_kh_settings().source_url,
            "shortcutUrls": {
                "de-DE": {
                    "clock": DEFAULT_CLOCK_SHORTCUT_URL,
                    "import": DEFAULT_SHORTCUT_URLS["import_shortcut_url"],
                    "siri": DEFAULT_SHORTCUT_URLS["siri_shortcut_url"],
                },
                "en-US": {
                    "clock": DEFAULT_SHORTCUT_URLS["clock_shortcut_url_en"],
                    "import": DEFAULT_SHORTCUT_URLS["import_shortcut_url_en"],
                    "siri": DEFAULT_SHORTCUT_URLS["siri_shortcut_url_en"],
                },
            },
            "emailReady": get_app_settings().SMTP_ENABLE,  # CI sets up a test mail server
            "draftMaxText": get_kh_settings().draft_max_text,
            "baseUrl": None if get_app_settings().is_default_base_url else get_app_settings().BASE_URL,
            "addressChangedAt": None,
            "media": False,
            "videoHelper": False,
            "youtube": False,
            "profile": "leicht",
        }


def test_shared_recipe_is_hidden_when_off(api_client: TestClient, share_token: str, share_links):
    share_links(False)
    assert api_client.get(api_routes.recipes_shared_token_id(share_token)).status_code == 404


def test_recipe_download_needs_the_login_when_off(
    api_client: TestClient, unique_user: TestUser, share_token: str, share_links
):
    """Mealie's download goes over a share link; without a login that link would open the recipe for anyone."""
    share_links(False)
    url = api_routes.recipes_shared_token_id_zip(share_token)
    assert api_client.get(url, headers=unique_user.token).status_code == 200
    guest = TestClient(api_client.app)  # the shared client keeps the cookies of every login
    assert guest.get(url).status_code == 404
    share_links(True)
    assert guest.get(url).status_code == 200


def test_a_visitor_with_a_share_link_gets_no_comments(
    api_client: TestClient, unique_user: TestUser, g2_user: TestUser, share_token: str, share_links
):
    """Comments carry the family's names, user names and who is an admin. The page never showed them to a visitor, but
    the data behind it and the download did."""
    share_links(True)
    url = api_routes.recipes_shared_token_id(share_token)
    recipe = api_client.get(url, headers=unique_user.token).json()
    comment = {"recipeId": recipe["id"], "text": "Nur für uns"}
    assert api_client.post(api_routes.comments, json=comment, headers=unique_user.token).status_code == 201

    guest = TestClient(api_client.app)  # the shared client keeps the cookies of every login
    assert guest.get(url).json()["comments"] == []
    assert guest.get(url, headers=g2_user.token).json()["comments"] == []  # another group's account is a visitor too
    download = ZipFile(BytesIO(guest.get(api_routes.recipes_shared_token_id_zip(share_token)).content))
    assert json.loads(download.read(f"{recipe['slug']}.json"))["comments"] == []

    assert [c["text"] for c in guest.get(url, headers=unique_user.token).json()["comments"]] == ["Nur für uns"]


def test_a_visitor_learns_nothing_about_the_family(
    api_client: TestClient, unique_user: TestUser, share_token: str, share_links
):
    """Neither from a linked recipe nor from the foods and tools: comments, who has what at home, what other programs
    stored, and the owner's id, which opens the profile picture."""
    share_links(True)
    headers, home = unique_user.token, unique_user.repos.households.get_one(unique_user.household_id).slug
    url = api_routes.recipes_shared_token_id(share_token)
    recipe = api_client.get(url, headers=headers).json()
    food = {"name": random_string(), "householdsWithIngredientFood": [home]}
    food = api_client.post(api_routes.foods, json=food, headers=headers).json()
    tool = {"name": random_string(), "householdsWithTool": [home]}
    tool = api_client.post(api_routes.organizers_tools, json=tool, headers=headers).json()
    linked = api_client.post(api_routes.recipes, json={"name": random_string()}, headers=headers).json()

    def fill(slug: str, **more) -> dict:
        """The recipe SLUG with the food, the tool, an extra and MORE."""
        lines = [{"quantity": 1, "food": food}, *more.pop("lines", [])]
        changes = {"recipeIngredient": lines, "tools": [tool], "extras": {"geheim": "EXTRA"}, **more}
        answer = api_client.patch(api_routes.recipes_slug(slug), json=changes, headers=headers)
        assert answer.status_code == 200
        return answer.json()

    comment = {"recipeId": fill(linked)["id"], "text": "Nur für uns"}
    assert api_client.post(api_routes.comments, json=comment, headers=headers).status_code == 201
    linked_recipe = api_client.get(api_routes.recipes_slug(linked), headers=headers).json()
    fill(recipe["slug"], lines=[{"quantity": 1, "referencedRecipe": linked_recipe}])

    secrets = ["Nur für uns", unique_user.username, unique_user.full_name, home, "EXTRA", str(unique_user.user_id)]
    guest = TestClient(api_client.app)  # the shared client keeps the cookies of every login
    zipped = ZipFile(BytesIO(guest.get(api_routes.recipes_shared_token_id_zip(share_token)).content))
    for seen in (guest.get(url).text, zipped.read(f"{recipe['slug']}.json").decode()):
        assert linked_recipe["name"] in seen and food["name"] in seen and tool["name"] in seen
        assert [secret for secret in secrets if secret in seen] == []

    family = guest.get(url, headers=headers).text
    assert [secret for secret in secrets if secret not in family] == []


def add_photo(api_client: TestClient, user: TestUser, slug: str) -> None:
    """Gives the recipe SLUG a photo, not marked as ours."""
    photo = {"files": {"image": ("a.png", png(60, 40), "image/png")}, "data": {"extension": "png"}}
    assert api_client.put(api_routes.recipes_slug_image(slug), **photo, headers=user.token).status_code == 200


DRAWING = '<img src="/kh-steps/fold-in.svg" alt="Unterheben" title="Von unten nach oben."/>'


def test_a_visitor_sees_photos_only_when_they_are_ours(
    api_client: TestClient, unique_user: TestUser, share_token: str, share_links
):
    """As in print (D43): the recipe's photo, its further ones and those in its texts. A recipe used as an ingredient
    goes by its own mark."""
    share_links(True)
    headers, url = unique_user.token, api_routes.recipes_shared_token_id(share_token)
    slug = api_client.get(url, headers=headers).json()["slug"]
    linked = api_client.post(api_routes.recipes, json={"name": random_string()}, headers=headers).json()
    add_photo(api_client, unique_user, linked)
    linked_recipe = api_client.get(api_routes.recipes_slug(linked), headers=headers).json()
    changes = {
        "recipeIngredient": [{"quantity": 1, "referencedRecipe": linked_recipe}],
        "recipeInstructions": [
            {"text": 'Rühren.<img src="/api/media/a.png" height="100%"/>'},
            {"text": "![](b.png)Ruhen.![Teig][c]"},
            {"text": DRAWING},  # Kochheft's own (D120), so it stays
        ],
    }
    assert api_client.patch(api_routes.recipes_slug(slug), json=changes, headers=headers).status_code == 200
    add_photo(api_client, unique_user, slug)
    asset = {"data": {"name": "Anschnitt", "icon": "mdi-file", "extension": "png"}, "files": {"file": png(60, 40)}}
    assert api_client.post(api_routes.recipes_slug_assets(slug), **asset, headers=headers).status_code == 200

    guest = TestClient(api_client.app)  # the shared client keeps the cookies of every login

    ids = [api_client.get(url, headers=headers).json()["id"], linked_recipe["id"]]

    def photos(**login) -> tuple[bool, int, list[str], bool, bool, list[bool]]:
        """What of the photos arrives: the main one, how many further ones, the steps, the linked one, the zip's, and
        each recipe's id, at which its photo opens without a login."""
        answer = guest.get(url, **login)
        recipe = answer.json()
        zipped = ZipFile(BytesIO(guest.get(api_routes.recipes_shared_token_id_zip(share_token), **login).content))
        return (
            bool(recipe["image"]),
            len(recipe["assets"]),
            [step["text"] for step in recipe["recipeInstructions"]],
            bool(recipe["recipeIngredient"][0]["referencedRecipe"]["image"]),
            "original.webp" in zipped.namelist(),
            [recipe_id in answer.text for recipe_id in ids],
        )

    steps = [step["text"] for step in changes["recipeInstructions"]]
    assert photos() == (False, 0, ["Rühren.", "Ruhen.", DRAWING], False, False, [False, False])
    assert photos(headers=headers) == (True, 1, steps, True, True, [True, True])
    set_flag(api_client, unique_user, slug)
    assert photos() == (True, 1, steps, False, True, [True, False])


def test_a_visitor_gets_a_lasting_id_that_is_nobodys(api_client: TestClient, share_token: str, share_links):
    """The same at every visit, so ticked ingredients stay ticked; one that an import of the zip accepts; and no folder
    is made for it on the server."""
    share_links(True)
    guest = TestClient(api_client.app)
    ids = {guest.get(api_routes.recipes_shared_token_id(share_token)).json()["id"] for _ in range(2)}
    assert guest.get(api_routes.recipes_shared_token_id_zip(share_token)).status_code == 200
    assert [UUID(recipe_id).version for recipe_id in ids] == [4]
    assert not get_app_dirs().RECIPE_DATA_DIR.joinpath(ids.pop()).exists()


@pytest.mark.asyncio
async def test_the_preview_of_a_share_link(
    api_client: TestClient, unique_user: TestUser, share_token: str, share_links
):
    """What a messenger shows of the link: our photo or else Kochheft's icon, never someone else's photo, and the
    address that opens without a login."""
    share_links(True)
    spa.__contents = "<!DOCTYPE html><html><head></head><body></body></html>"
    group = unique_user.repos.groups.get_by_slug_or_id(unique_user.group_id)
    recipe = api_client.get(api_routes.recipes_shared_token_id(share_token), headers=unique_user.token).json()
    add_photo(api_client, unique_user, recipe["slug"])

    async def preview() -> str:
        unique_user.repos.session.expire_all()  # the photo and its mark came over the API
        answer = await spa.serve_shared_recipe_with_meta(group.slug, share_token, session=unique_user.repos.session)
        return answer.body.decode()

    foreign, photo = await preview(), f"/api/media/recipes/{recipe['id']}/images/original.webp"
    assert photo not in foreign and "mealie-recipes" not in foreign
    assert f'{get_app_settings().BASE_URL}/icons/android-chrome-512x512.png"' in foreign
    assert f'{get_app_settings().BASE_URL}/g/{group.slug}/shared/r/{share_token}"' in foreign
    set_flag(api_client, unique_user, recipe["slug"])
    assert photo in await preview()


def test_shared_recipe_is_visible_when_on(api_client: TestClient, share_token: str, share_links):
    share_links(True)
    assert api_client.get(api_routes.recipes_shared_token_id(share_token)).status_code == 200


@pytest.mark.asyncio
async def test_shared_recipe_page_shows_no_recipe_when_off(unique_user: TestUser, share_token: str, share_links):
    share_links(False)
    spa.__contents = "<!DOCTYPE html><html><head></head><body></body></html>"
    group = unique_user.repos.groups.get_by_slug_or_id(unique_user.group_id)
    assert group

    response = await spa.serve_shared_recipe_with_meta(group.slug, share_token, session=unique_user.repos.session)
    assert response.status_code == 404


def test_new_group_is_private_and_shows_no_announcements(api_client: TestClient, admin_user: TestUser):
    response = api_client.post(api_routes.admin_groups, json={"name": random_string()}, headers=admin_user.token)
    assert response.status_code == 201
    group = response.json()

    assert group["preferences"]["privateGroup"] is True
    assert group["preferences"]["showAnnouncements"] is False
    assert api_client.get(api_routes.explore_groups_group_slug_recipes(group["slug"])).status_code == 404


def test_features_name_the_poll_interval(api_client: TestClient):
    assert api_client.get("/api/kh/features").json()["noticePollMinutes"] == 5


VALID_SHORTCUT = "https://www.icloud.com/shortcuts/0123456789abcdefABCDEF"


def test_clock_shortcut_url_is_the_kochheft_timer_by_default(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("KH_CLOCK_SHORTCUT_URL", raising=False)
    assert KhSettings().clock_shortcut_url == DEFAULT_CLOCK_SHORTCUT_URL
    assert DEFAULT_CLOCK_SHORTCUT_URL == "https://www.icloud.com/shortcuts/c6b533e1ee864389831f5a2d7801a9c9"


def test_an_empty_clock_shortcut_url_keeps_the_default(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("KH_CLOCK_SHORTCUT_URL", "")  # what Compose passes for an empty line in .env
    assert KhSettings().clock_shortcut_url == DEFAULT_CLOCK_SHORTCUT_URL


@pytest.mark.parametrize("url", [VALID_SHORTCUT, VALID_SHORTCUT + "/"])
def test_clock_shortcut_url_passes_a_shortcuts_link(monkeypatch: pytest.MonkeyPatch, url: str):
    monkeypatch.setenv("KH_CLOCK_SHORTCUT_URL", url)
    assert KhSettings().clock_shortcut_url == url


@pytest.mark.parametrize(
    "url",
    [
        "http://www.icloud.com/shortcuts/abc123",
        "https://example.com/shortcuts/abc123",
        "https://www.icloud.com.evil.test/shortcuts/abc123",
        "https://www.icloud.com/shortcuts/",
        "https://www.icloud.com/shortcuts/abc123?x=1",
        "javascript:alert(1)",
    ],
)
def test_clock_shortcut_url_drops_anything_else_and_warns(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, url: str
):
    monkeypatch.setenv("KH_CLOCK_SHORTCUT_URL", url)
    with caplog.at_level("WARNING"):
        assert KhSettings().clock_shortcut_url is None
    assert "KH_CLOCK_SHORTCUT_URL" in caplog.text
    assert url not in caplog.text


def test_features_name_the_base_url_only_when_it_is_set(api_client: TestClient, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(get_app_settings(), "BASE_URL", "https://kochen.example.com")
    assert api_client.get("/api/kh/features").json()["baseUrl"] == "https://kochen.example.com"
    monkeypatch.setattr(get_app_settings(), "BASE_URL", "http://localhost:8080")
    assert api_client.get("/api/kh/features").json()["baseUrl"] is None


def test_features_report_the_shortcut_url(api_client: TestClient, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(get_kh_settings(), "clock_shortcut_url", VALID_SHORTCUT)
    assert api_client.get("/api/kh/features").json()["shortcutUrls"]["de-DE"]["clock"] == VALID_SHORTCUT


@pytest.mark.parametrize("field", ["clock", "import", "siri"])
def test_english_shortcut_urls_come_from_their_own_settings(monkeypatch: pytest.MonkeyPatch, field: str):
    monkeypatch.setenv(f"KH_{field.upper()}_SHORTCUT_URL_EN", VALID_SHORTCUT)
    settings = KhSettings()
    assert settings.shortcut_urls()["en-US"][field] == VALID_SHORTCUT
    assert settings.shortcut_urls()["de-DE"][field] != VALID_SHORTCUT  # the German link is untouched
    monkeypatch.setenv(f"KH_{field.upper()}_SHORTCUT_URL_EN", "https://example.com/x")
    assert KhSettings().shortcut_urls()["en-US"][field] is None


@pytest.mark.parametrize(
    "field, url",
    [
        ("import", "https://www.icloud.com/shortcuts/647f18573b364b2c883ee0d2d5e70fcf"),
        ("clock", "https://www.icloud.com/shortcuts/0b52561241d441cd8581de23b5250166"),
        ("siri", "https://www.icloud.com/shortcuts/7df86c46bd414d50a8c8355d8267405b"),
    ],
)
def test_english_shortcuts_are_built_in(monkeypatch: pytest.MonkeyPatch, field: str, url: str):
    monkeypatch.delenv(f"KH_{field.upper()}_SHORTCUT_URL_EN", raising=False)
    assert KhSettings().shortcut_urls()["en-US"][field] == url


@pytest.mark.parametrize("name", ["KH_IMPORT_SHORTCUT_URL", "KH_SIRI_SHORTCUT_URL"])
def test_import_and_siri_shortcut_urls_take_only_shortcuts_links(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, name: str
):
    field = name.removeprefix("KH_").lower()
    monkeypatch.setenv(name, VALID_SHORTCUT)
    assert getattr(KhSettings(), field) == VALID_SHORTCUT
    monkeypatch.setenv(name, "https://example.com/shortcuts/abc123")
    with caplog.at_level("WARNING"):
        assert getattr(KhSettings(), field) is None
    assert name in caplog.text
    monkeypatch.setenv(name, "")  # what Compose passes for an empty line in .env: the built-in link
    assert getattr(KhSettings(), field) == DEFAULT_SHORTCUT_URLS[field]


def test_import_and_siri_shortcuts_are_built_in(monkeypatch: pytest.MonkeyPatch):
    """The maintainer's shared shortcuts ask for address and key on adding, so every install can offer them."""
    monkeypatch.delenv("KH_IMPORT_SHORTCUT_URL", raising=False)
    monkeypatch.delenv("KH_SIRI_SHORTCUT_URL", raising=False)
    assert KhSettings().import_shortcut_url == "https://www.icloud.com/shortcuts/3fd264e8918848f7b1022edd57e2210c"
    assert KhSettings().siri_shortcut_url == "https://www.icloud.com/shortcuts/28389dd5c63c42d2bfb983ba09201d04"


def test_every_setting_the_env_example_offers_reaches_kochheft():
    """A KH_ setting in kh/ops/.env.example that Kochheft reads must also be passed on in docker-compose.yml, else
    setting it in .env does nothing (the compose file lists each variable on its own)."""
    root = Path(__file__).parents[3]
    offered = set(re.findall(r"^#?\s*(KH_[A-Z0-9_]+)=", (root / "kh/ops/.env.example").read_text(), re.M))
    passed = set(re.findall(r"^\s+(KH_[A-Z0-9_]+):", (root / "kh/ops/docker-compose.yml").read_text(), re.M))
    read_by_kochheft = {f"KH_{name.upper()}" for name in KhSettings.model_fields}
    assert sorted((offered & read_by_kochheft) - passed) == []
