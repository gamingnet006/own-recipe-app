"""KH: the QR codes in printed recipes (D115): one lasting link per recipe, what a scan opens with share links on and
off, and the PDF of the recipe as it is now."""

import io
from collections.abc import Generator
from uuid import uuid4

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from pypdf import PdfReader

from mealie.kh.addons.models import KhHouseholdAddons
from mealie.kh.addons.schemas import AddonFlags
from mealie.kh.addons.service import save_flags
from mealie.kh.amounts.models import KhIngredientExtra
from mealie.kh.books.recipe_pdf import ingredient_text, plain
from mealie.kh.features.settings import get_kh_settings
from mealie.schema.recipe.recipe import RecipeDraft
from mealie.schema.recipe.recipe_ingredient import IngredientFoodCreate, IngredientUnitCreate, RecipeIngredient
from tests.kh.books.test_kh_books_routes import KH, new_recipe, set_flag
from tests.kh.drafts.helpers import png
from tests.utils import api_routes, random_string
from tests.utils.fixture_schemas import TestUser

LITRE = IngredientUnitCreate(name="Liter", abbreviation="l", use_abbreviation=True, fraction=False)
CLOVE = IngredientUnitCreate(name="Zehe", plural_name="Zehen")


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


def change(api_client: TestClient, user: TestUser, slug: str, **changes) -> dict:
    """The recipe SLUG with CHANGES, as the editor saves it."""
    recipe = api_client.get(api_routes.recipes_slug(slug), headers=user.token).json()
    response = api_client.put(api_routes.recipes_slug(slug), json=recipe | changes, headers=user.token)
    assert response.status_code == 200
    return response.json()


def scan(guest: TestClient, token: str, language: str = "de-DE"):
    return guest.get(f"{KH}/print/r/{token}", headers={"Accept-Language": language})


def pdf_text(content: bytes) -> str:
    return "\n".join(page.extract_text() for page in PdfReader(io.BytesIO(content)).pages)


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


def test_a_scan_opens_the_recipe_as_it_is_now(
    api_client: TestClient, unique_user: TestUser, guest: TestClient, share_links
):
    share_links(host=True, household=True)
    slug = new_recipe(api_client, unique_user)
    token = links(api_client, unique_user, slug)[slug]
    # after the print the recipe gets another name (and so another address) and its amounts
    unit = {"name": random_string(), "abbreviation": "l", "useAbbreviation": True, "fraction": False}
    unit = api_client.post(api_routes.units, json=unit, headers=unique_user.token).json()
    lines = [
        {"quantity": 1.5, "unit": unit, "note": "Milch", "referenceId": str(uuid4())},
        {"quantity": 2, "note": "Birnen", "referenceId": str(uuid4())},
    ]
    steps = [{"text": "Alles **gut** verrühren."}]
    recipe = change(
        api_client, unique_user, slug, name="Grießbrei von heute", recipeIngredient=lines, recipeInstructions=steps
    )
    session = unique_user.repos.session
    session.add(
        KhIngredientExtra(
            session=session, recipe_id=recipe["id"], reference_id=lines[1]["referenceId"], upper=3, fixed=False
        )
    )
    session.commit()

    response = scan(guest, token)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == 'inline; filename="griessbrei-von-heute.pdf"'
    assert response.headers["cache-control"] == "private, no-cache"
    text = pdf_text(response.content)
    assert "Grießbrei von heute" in text and "Alles gut verrühren." in text
    assert "1,5 l Milch" in text and "2–3 Birnen" in text
    assert "1.5 l Milch" in pdf_text(scan(guest, token, "en-US").content)


def test_the_pdf_shows_only_a_photo_of_ours(
    api_client: TestClient, unique_user: TestUser, guest: TestClient, share_links
):
    share_links(host=True, household=True)
    slug = new_recipe(api_client, unique_user)
    token = links(api_client, unique_user, slug)[slug]
    photo = {"files": {"image": ("a.png", png(60, 40), "image/png")}, "data": {"extension": "png"}}
    assert api_client.put(api_routes.recipes_slug_image(slug), **photo, headers=unique_user.token).status_code == 200

    def photos() -> int:
        return len(PdfReader(io.BytesIO(scan(guest, token).content)).pages[0].images)

    assert photos() == 0
    set_flag(api_client, unique_user, slug)
    assert photos() == 1


@pytest.mark.parametrize(("host", "household"), [(False, True), (True, False)])
def test_without_share_links_a_scan_leads_to_the_recipe_page(
    api_client: TestClient, unique_user: TestUser, guest: TestClient, share_links, host: bool, household: bool
):
    """The page asks for the login; the scan itself tells a stranger nothing."""
    share_links(host=host, household=household)
    slug = new_recipe(api_client, unique_user)
    response = scan(guest, links(api_client, unique_user, slug)[slug])
    group = unique_user.repos.groups.get_by_slug_or_id(unique_user.group_id)
    assert response.status_code == 307
    assert response.headers["location"] == f"/g/{group.slug}/r/{slug}"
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


@pytest.mark.parametrize(
    ("line", "upper", "german", "english"),
    [
        (RecipeIngredient(quantity=1.5, unit=LITRE, note="Milch"), None, "1,5 l Milch", "1.5 l Milch"),
        (RecipeIngredient(quantity=0.5, unit=LITRE, note="Milch"), 0.75, "0,5–0,75 l Milch", "0.5–0.75 l Milch"),
        (RecipeIngredient(quantity=1, unit=CLOVE, note="Lauch"), 2, "1–2 Zehen Lauch", "1–2 Zehen Lauch"),
        (RecipeIngredient(quantity=1, note="Mehl Type 5.50"), None, "1 Mehl Type 5.50", "1 Mehl Type 5.50"),
        (RecipeIngredient(quantity=0, note="Salz"), None, "Salz", "Salz"),
        (RecipeIngredient(quantity=1, food=IngredientFoodCreate(name="Ei")), None, "1 Ei", "1 Ei"),
        (RecipeIngredient(quantity=1, referenced_recipe=RecipeDraft(name="Pesto")), None, "1 Pesto", "1 Pesto"),
    ],
)
def test_ingredient_text(line: RecipeIngredient, upper: float | None, german: str, english: str):
    """Mealie's own text knows no range, no decimal comma and no linked recipe."""
    assert ingredient_text(line, upper, "de-DE") == german
    assert ingredient_text(line, upper, "en-US") == english


@pytest.mark.parametrize(
    ("text", "shown"),
    [
        ('Den **Teig** ruhen lassen.<img src="/a.webp" height="100%" width="100%"/>', "Den Teig ruhen lassen."),
        ("![Bild](/api/media/a.webp)Gut *rühren*.", "Gut rühren."),
        ("Siehe [das Video](https://example.com/v).", "Siehe das Video."),
        ("## Teig\nMehl sieben.", "Teig\nMehl sieben."),
        ("Bei <80 °C garen, nie >90 °C.", "Bei <80 °C garen, nie >90 °C."),
        ("Form 20 * 30 cm * 5 cm", "Form 20 * 30 cm * 5 cm"),
        ("- Mehl\n- Salz", "- Mehl\n- Salz"),
    ],
)
def test_markup_shows_as_text(text: str, shown: str):
    """The PDF is plain text: what the recipe page renders must not stand there as signs."""
    assert plain(text) == shown
