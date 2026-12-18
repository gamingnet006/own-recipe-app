"""KH: tests for translating a page's recipe data (D113): a page in another language than the recipe language is
translated by Mealie's own translate step with one AI request; pages in the recipe language, pages that do not name
their language and installations without a recipe language stay as they are, without AI."""

import asyncio
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from mealie.kh.ai.errors import AIUnavailableError
from mealie.kh.drafts.translate import needs_translation, page_language, translate_recipe
from mealie.kh.features.settings import get_kh_settings
from mealie.lang import get_locale_provider
from mealie.schema.openai.recipe import OpenAIRecipe
from mealie.schema.recipe.recipe import RecipeDraft
from mealie.schema.recipe.recipe_ingredient import RecipeIngredient
from mealie.schema.recipe.recipe_step import RecipeStep
from mealie.services.openai.openai import OpenAINotEnabledException, OpenAIService
from tests.kh.drafts.conftest import DATA
from tests.kh.drafts.helpers import get_draft, post_draft
from tests.utils.fixture_schemas import TestUser

LINK = "https://example.org/test-pancakes"


@pytest.fixture
def fake_translation(monkeypatch: pytest.MonkeyPatch) -> Callable[[OpenAIRecipe | Exception], list[str]]:
    """Replaces the AI's answer with a recorded translation or an error (D23); returns the messages it was sent."""

    def use(answer: OpenAIRecipe | Exception) -> list[str]:
        asked: list[str] = []

        async def get_response(self: OpenAIService, prompt: str, message: str, *, response_schema: type) -> Any:
            asked.append(message)
            if isinstance(answer, Exception):
                raise answer
            return answer

        monkeypatch.setattr(OpenAIService, "get_response", get_response)
        return asked

    return use


def recorded() -> OpenAIRecipe:
    return OpenAIRecipe.model_validate_json((DATA / "translation.json").read_text())


def ready_draft(api_client: TestClient, user: TestUser) -> dict[str, Any]:
    draft_id = post_draft(api_client, user, data={"url": LINK}).json()["id"]
    draft = get_draft(api_client, user, draft_id).json()
    assert draft["status"] == "ready"
    return draft


def test_the_page_language_comes_from_the_html_tag():
    assert page_language('<!doctype html><html lang="en-GB"><head>') == "en-GB"
    assert page_language("<HTML class='x' LANG='fr'>") == "fr"
    assert page_language("<html><head><title>lang=en</title>") is None


@pytest.mark.parametrize(
    ("page", "target", "expected"),
    [
        ("en-GB", "German", True),
        ("fr", "English", True),
        ("de", "German", False),
        ("de-AT", "German", False),
        ("en", "English", False),
        (None, "German", False),  # a page that does not say its language stays as it is
        ("en", None, False),  # no recipe language: nothing is translated
    ],
)
def test_only_a_page_in_another_known_language_is_translated(page: str | None, target: str | None, expected: bool):
    assert needs_translation(page, target) is expected


def test_a_page_in_another_language_is_translated_with_one_request(
    api_client: TestClient, unique_user: TestUser, fake_page, fake_ai, fake_translation, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(get_kh_settings(), "recipe_language", "German")
    fake_page("page-en.html")
    calls = fake_ai("recipe.json")
    asked = fake_translation(recorded())
    recipe = ready_draft(api_client, unique_user)["recipe"]
    assert recipe["name"] == "Testpfannkuchen"
    assert recipe["recipeInstructions"][0]["text"] == "Alles zu einem glatten Teig verquirlen."
    assert recipe["orgURL"] == LINK
    assert len(asked) == 1
    assert asked[0].startswith("Translate the recipe below into German.")
    assert calls == []  # the AI translates the page's data, it does not read the page


def test_a_page_in_the_recipe_language_asks_no_ai(
    api_client: TestClient, unique_user: TestUser, fake_page, fake_translation, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(get_kh_settings(), "recipe_language", "German")
    fake_page("page.html")
    asked = fake_translation(recorded())
    assert ready_draft(api_client, unique_user)["recipe"]["name"] == "Testkuchen"
    assert asked == []


def test_without_a_recipe_language_a_foreign_page_stays_as_it_is(
    api_client: TestClient, unique_user: TestUser, fake_page, fake_translation, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(get_kh_settings(), "recipe_language", None)
    fake_page("page-en.html")
    asked = fake_translation(recorded())
    assert ready_draft(api_client, unique_user)["recipe"]["name"] == "Test pancakes"
    assert asked == []


@pytest.mark.parametrize("error", [OpenAINotEnabledException(), AIUnavailableError()])
def test_a_failed_translation_keeps_the_page_recipe(
    api_client: TestClient,
    unique_user: TestUser,
    fake_page,
    fake_translation,
    monkeypatch: pytest.MonkeyPatch,
    error: Exception,
):
    monkeypatch.setattr(get_kh_settings(), "recipe_language", "German")
    fake_page("page-en.html")
    fake_translation(error)
    assert ready_draft(api_client, unique_user)["recipe"]["name"] == "Test pancakes"


def test_the_translation_keeps_the_pages_picture_and_address(unique_user: TestUser, fake_translation):
    fake_translation(recorded())
    page = RecipeDraft(
        name="Test pancakes",
        image="https://example.org/test-pancakes.jpg",
        org_url=LINK,
        recipe_ingredient=[RecipeIngredient(note="200 g flour")],
        recipe_instructions=[RecipeStep(text="Whisk everything into a smooth batter.")],
    )
    ai = SimpleNamespace(repos=unique_user.repos, translator=get_locale_provider(), user=None, household=None)
    translated = asyncio.run(translate_recipe(page, "German", ai))  # type: ignore[arg-type]
    assert translated is not None
    assert translated.name == "Testpfannkuchen"
    assert translated.image == "https://example.org/test-pancakes.jpg"
    assert translated.org_url == LINK
