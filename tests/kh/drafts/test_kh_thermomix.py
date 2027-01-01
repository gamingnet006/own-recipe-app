"""KH: recipes for the Thermomix (D119): the steps of a Rezeptwelt page come along one by one, and the symbols on a page
or a photo become words."""

import asyncio
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from fastapi.testclient import TestClient
from recipe_scrapers import scrape_html

from mealie.kh.drafts.thermomix import plain_symbols
from mealie.lang.providers import get_locale_provider
from mealie.services.recipe.import_workflow.compilers.image import ImageCompiler
from mealie.services.scraper.scraper_strategies import RecipeScraperPackage
from tests.kh.drafts.helpers import get_draft, post_draft
from tests.utils.fixture_schemas import TestUser

LINK = "https://www.rezeptwelt.de/suppen-rezepte/kuerbissuppe-mit-brot/abc-123"


def test_the_steps_of_a_rezeptwelt_page_come_one_by_one(
    api_client: TestClient, unique_user: TestUser, fake_page, fake_ai
):
    fake_page("page-rezeptwelt.html")
    calls = fake_ai("recipe.json")
    response = post_draft(api_client, unique_user, data={"url": LINK})
    draft = get_draft(api_client, unique_user, response.json()["id"]).json()

    assert (draft["status"], draft["recipe"]["name"]) == ("ready", "Kürbissuppe mit Brot")
    assert [(step["title"], step["text"]) for step in draft["recipe"]["recipeInstructions"]] == [
        ("Suppe", "Zwiebel in den Mixtopf geben, 5 Sek./Stufe 5 zerkleinern."),
        ("", "20 g Öl zugeben und 3 Min./120°C/Stufe 1 andünsten. (Statt Öl geht auch Butter.)"),
        ("", "Kürbis und Wasser zugeben, 20 Min./100°C/Linkslauf /Sanftrührstufe garen."),
        ("Brot dazu", "Mehl, Wasser und Hefe in den Mixtopf geben."),
        ("", "3 Min./Teigstufe kneten."),
        ("", "Bei 220 °C 20 Min. backen."),
    ]
    assert not any(step["summary"] for step in draft["recipe"]["recipeInstructions"])
    assert calls == []


def test_a_page_without_section_names_keeps_its_steps():
    """recipe_scrapers reads only the <p> of these pages: it found one step here, and none on a page without a <p>."""
    page = (Path(__file__).parent / "data" / "page-rezeptwelt.html").read_text()
    scraped = scrape_html(re.sub(r"<h5.*?</h5>", "", page), org_url=LINK, supported_only=False)
    reader = RecipeScraperPackage(LINK, get_locale_provider(), repos=None)  # type: ignore[arg-type]
    steps = reader.clean_scraper(scraped, LINK)[0].recipe_instructions or []
    starts = ["Zwiebel in d", "20 g Öl zuge", "Kürbis und W", "Mehl, Wasser", '3 Min./" Mod', "Bei 220 °C 2"]
    assert [step.text[:12] for step in steps] == starts


def test_symbol_names_become_plain_words():
    assert plain_symbols('in den "Mixtopf geschlossen" geben') == "in den Mixtopf geben"
    assert plain_symbols('8 Min/Varoma/ "Linkslauf" /Stufe "Sanftrührstufe" garen') == (
        "8 Min/Varoma/ Linkslauf /Sanftrührstufe garen"
    )
    assert plain_symbols('3 Min./Stufe " Modus „Teig kneten“" kneten') == "3 Min./Teigstufe kneten"
    assert plain_symbols('1 Min./"Modus „Erwärmen“" 37 Grad') == "1 Min./Modus „Erwärmen“ 37 Grad"
    assert plain_symbols('3Min" Modus „Teig kneten“"kneten, Stufe 1"Linkslauf""Sanftrührstufe"') == (
        "3Min Teigstufe kneten, Stufe 1 Linkslauf Sanftrührstufe"
    )
    assert plain_symbols('22 Min./100°C/Stufe"Sanftrührstufe"') == "22 Min./100°C/Sanftrührstufe"
    for text in ('Den Deckel "richtig" schließen', "Mixtopf geschlossen halten", "Den Teig kneten"):
        assert plain_symbols(text) == text


def test_with_a_photo_the_ai_is_told_which_word_each_sign_stands_for():
    asked: list[str] = []

    async def get_response(prompt: str, message: str, **kwargs: Any) -> None:
        asked.append(message)

    ai = SimpleNamespace(get_prompt=lambda name: name, get_response=get_response)
    source = SimpleNamespace(images=[Path("page.jpg")])
    asyncio.run(ImageCompiler(SimpleNamespace(input=source, ai=ai)).compile())  # type: ignore[arg-type]
    message = " ".join(asked[0].split())
    assert message.startswith("Attached is 1 image of a single recipe.")
    for word in ("Sanftrührstufe", "Linkslauf aus", "Teigstufe", "Mixtopf", "gentle stir setting", "reverse off"):
        assert word in message
    # on photos of a cookbook "Stufe 2" became a sign, and the oven's "200°" in the side column was lost; the bracket
    # for a fan oven needs the °C
    assert "copy every number as printed" in message
    assert "write it into the step that bakes" in message and "with °C even where the page has only °" in message
