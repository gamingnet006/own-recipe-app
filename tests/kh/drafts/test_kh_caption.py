"""KH: the rule-based caption reader: structured descriptions are read without AI, anything else returns None and the
AI reads it. All captions are invented for these tests; the AI is a recorded answer (D23)."""

import pytest
from fastapi.testclient import TestClient

from mealie.core.exceptions import RateLimitError
from mealie.kh.drafts import recognize
from mealie.kh.drafts.caption import caption_language, parse_caption, read_clean_caption, step_texts
from mealie.kh.features.settings import get_kh_settings
from mealie.kh.i18n.messages import say
from mealie.services.openai.openai import OpenAINotEnabledException
from tests.kh.drafts.helpers import DRAFTS, get_draft, post_draft
from tests.kh.drafts.test_kh_drafts_text_format import EXPORT
from tests.utils.fixture_schemas import TestUser

GERMAN = """🍝 | KÄSE-SCHINKEN-NUDELN | 🍝
Schnell, einfach, lecker!

🛒 IHR BRAUCHT:
• 250 g Nudeln
• 150 g Schinken
• 1 Becher Sahne
etwas Salz

👩‍🍳 UND SO GEHTS:
1️⃣ Nudeln in Salzwasser kochen.
Abgießen und beiseitestellen.
2️⃣ Schinken anbraten, Sahne dazugeben.
3. Alles mischen.

Für 4 Portionen, Backzeit 25 Minuten
#nudeln #schnellundlecker @oma_kocht
https://example.org/rezept
"""
TIKTOK = (
    "Pfannkuchen Zutaten: • 250g Mehl • 2 Eier • 500 ml Milch Zubereitung: 1. Alles verrühren. "
    "2. In der Pfanne ausbacken. #pfannkuchen"
)
ENGLISH = """Quick pancakes
Ingredients:
- 1 cup flour
- 2 eggs
- 1 cup milk
Method:
1) Whisk everything.
2) Fry in a pan.
Serves 4"""
SECTIONS = """Lasagne
Für den Teig:
250 g Mehl
2 Eier
Für die Soße:
400 g Tomaten
1 Zwiebel
Zubereitung:
Teig kneten.
Soße kochen."""


def test_step_numbers_count_without_a_space_and_with_a_bracket():
    assert step_texts(["1.Kochen.", "2.) Backen.", "Ruhen lassen."]) == ["Kochen.", "Backen. Ruhen lassen."]
    assert step_texts(["1.5 l Wasser kochen.", "10:30 Uhr essen."]) == ["1.5 l Wasser kochen.", "10:30 Uhr essen."]


def test_a_german_caption_is_read_with_title_ingredients_steps_and_info():
    recipe = parse_caption(GERMAN)
    assert recipe
    assert recipe.name == "KÄSE-SCHINKEN-NUDELN"
    assert [i.note for i in recipe.recipe_ingredient] == [
        "250 g Nudeln",
        "150 g Schinken",
        "1 Becher Sahne",
        "etwas Salz",
    ]
    assert [s.text for s in recipe.recipe_instructions] == [
        "Nudeln in Salzwasser kochen. Abgießen und beiseitestellen.",
        "Schinken anbraten, Sahne dazugeben.",
        "Alles mischen.",
    ]
    assert recipe.recipe_servings == 4
    assert recipe.perform_time == "25 Minuten"
    everything = recipe.model_dump_json()
    assert not any(junk in everything for junk in ("#", "@", "http", "🍝", "UND SO GEHTS", "IHR BRAUCHT"))


def test_a_one_line_caption_with_inline_bullets_and_numbers_is_read():
    recipe = parse_caption(TIKTOK)
    assert recipe
    assert recipe.name == "Pfannkuchen"
    assert [i.note for i in recipe.recipe_ingredient] == ["250g Mehl", "2 Eier", "500 ml Milch"]
    assert [s.text for s in recipe.recipe_instructions] == ["Alles verrühren.", "In der Pfanne ausbacken."]


def test_an_english_caption_is_read():
    recipe = parse_caption(ENGLISH)
    assert recipe
    assert recipe.name == "Quick pancakes"
    assert [i.note for i in recipe.recipe_ingredient] == ["1 cup flour", "2 eggs", "1 cup milk"]
    assert [s.text for s in recipe.recipe_instructions] == ["Whisk everything.", "Fry in a pan."]
    assert recipe.recipe_servings == 4


@pytest.mark.parametrize("line", ["Für 1 Portion", "für 1 Person", "Für 2 Personen", "Serves 1"])
def test_singular_servings_are_read_too(line: str):
    recipe = parse_caption(f"Porridge\n{line}\nZutaten:\n- 50 g Haferflocken\n- 150 ml Milch\nZubereitung:\n1. Kochen.")
    assert recipe and recipe.recipe_servings == float(line.split()[1])


def test_sub_headings_become_ingredient_section_titles():
    recipe = parse_caption(SECTIONS)
    assert recipe
    assert [(i.title, i.note) for i in recipe.recipe_ingredient] == [
        ("Für den Teig", "250 g Mehl"),
        (None, "2 Eier"),
        ("Für die Soße", "400 g Tomaten"),
        (None, "1 Zwiebel"),
    ]
    assert [s.text for s in recipe.recipe_instructions] == ["Teig kneten.", "Soße kochen."]


def test_a_heading_with_a_qualifier_is_a_section_title():
    recipe = parse_caption("Kuchen\nZutaten:\n200 g Mehl\nZutaten für die Soße:\n100 ml Sahne\nAnleitung:\nBacken.")
    assert recipe
    assert [i.title for i in recipe.recipe_ingredient] == [None, "Zutaten für die Soße"]


def test_ingredients_without_headings_need_an_amount_or_bullet_run_and_numbered_steps():
    recipe = parse_caption("Omas Brot\n500 g Mehl\n1 Würfel Hefe\n1. Teig kneten.\n2. Backen.")
    assert recipe
    assert [i.note for i in recipe.recipe_ingredient] == ["500 g Mehl", "1 Würfel Hefe"]


@pytest.mark.parametrize(
    "text",
    [
        "Omas Brot\nZutaten:\n500 g Mehl\n1 Würfel Hefe",  # ingredients only: the sound or the AI reads the steps
        "Omas Brot\nZutaten:\n500 g Mehl\nZubereitung:\nKneten.",  # one ingredient is no list
        "Heute gibt's was Leckeres! Ich liebe Kuchen, ihr auch? #food",  # chatty, no structure
        "Omas Brot\n500 g Mehl\n1 Würfel Hefe\nKneten und backen.",  # no steps heading, no numbers
        "Zutaten:\n500 g Mehl\n1 Ei\nZubereitung:\nKneten.",  # no title
        "",
    ],
)
def test_text_that_is_not_structured_enough_is_left_to_the_ai(text: str):
    assert parse_caption(text) is None


def test_a_time_line_is_no_ingredient_or_title():
    recipe = parse_caption(
        "Zubereitungszeit 30 Min\nZitronenkuchen\nZutaten:\n3 Eier\n200 g Zucker\nZubereitung:\nRühren."
    )
    assert recipe
    assert recipe.name == "Zitronenkuchen"
    assert recipe.prep_time == "30 Min"
    assert len(recipe.recipe_ingredient) == 2


# --- the clean reading that saves the AI (D106) ---


@pytest.mark.parametrize("text", [GERMAN, ENGLISH, SECTIONS])
def test_a_clean_caption_is_read_like_parse_caption(text: str):
    clean, loose = read_clean_caption(text), parse_caption(text)
    assert clean and loose
    assert [i.note for i in clean.recipe_ingredient] == [i.note for i in loose.recipe_ingredient]
    assert [s.text for s in clean.recipe_instructions] == [s.text for s in loose.recipe_instructions]


def test_the_intro_of_a_clean_caption_becomes_the_description():
    recipe = read_clean_caption(GERMAN)
    assert recipe
    assert recipe.description == "Schnell, einfach, lecker!"
    assert read_clean_caption(SECTIONS).description == ""  # type: ignore[union-attr]


HEADLESS = "Omas Brot\n500 g Mehl\n1 Würfel Hefe\n1. Teig kneten.\n2. Backen."  # readable, but not cleanly
LONG_STEP = " ".join(["Rühren"] * 61) + "."


@pytest.mark.parametrize(
    "text",
    [
        HEADLESS,  # ingredients without a heading are a guess
        "Omas Brot\n1 Prise Salz\nZutaten:\n500 g Mehl\n1 Würfel Hefe\nZubereitung:\nKneten.",  # an amount before it
        "Omas Brot\nZutaten:\n500 g Mehl\nich nehme das Mehl vom Bäcker nebenan\nZubereitung:\nKneten.",  # a sentence
        f"Omas Brot\nZutaten:\n500 g Mehl\n1 Würfel Hefe\nZubereitung:\n{LONG_STEP}",  # prose the AI splits better
    ],
)
def test_text_the_parser_reads_but_not_cleanly_goes_to_the_ai_first(text: str):
    assert parse_caption(text)
    assert read_clean_caption(text) is None


# --- through the draft intake ---


AI_MODEL = "Testanbieter (test-model)"


def kinds(draft: dict) -> list[str]:
    """The kinds of a draft's warnings."""
    return [warning["kind"] for warning in draft["warnings"]]


def test_a_clean_text_draft_is_read_without_asking_the_ai(api_client: TestClient, unique_user: TestUser, fake_ai):
    calls = fake_ai("recipe.json")
    response = post_draft(api_client, unique_user, data={"text": GERMAN})
    draft = get_draft(api_client, unique_user, response.json()["id"]).json()
    assert (draft["status"], draft["aiModel"], draft["aiLocal"], calls) == ("ready", None, None, [])
    assert draft["recipe"]["name"] == "KÄSE-SCHINKEN-NUDELN"
    assert draft["recipe"]["recipeIngredient"][0]["quantity"] == 250  # the amount reading of D39 ran afterwards
    assert "read_without_ai" not in kinds(draft)  # no AI is set up, so there is nothing to read it again with


def test_a_text_read_but_not_cleanly_asks_the_ai_first(api_client: TestClient, unique_user: TestUser, fake_ai):
    calls = fake_ai("recipe.json")
    response = post_draft(api_client, unique_user, data={"text": HEADLESS})
    assert get_draft(api_client, unique_user, response.json()["id"]).json()["status"] == "ready"
    assert [call["content"] for call in calls] == [HEADLESS]


def test_a_video_text_with_spoken_words_asks_the_ai(api_client: TestClient, unique_user: TestUser, fake_ai):
    calls = fake_ai("recipe.json")
    text = f"{GERMAN}\n\n{say('sound_heading', 'de-DE')}\nDas schmeckt richtig gut."
    post_draft(api_client, unique_user, data={"text": text})
    assert len(calls) == 1


@pytest.mark.parametrize("error", [OpenAINotEnabledException(), RateLimitError("quota")])
def test_a_structured_text_draft_falls_back_to_the_parser_without_a_usable_ai(
    api_client: TestClient, unique_user: TestUser, fake_ai, error: Exception
):
    calls = fake_ai(error)
    response = post_draft(api_client, unique_user, data={"text": HEADLESS})
    draft = get_draft(api_client, unique_user, response.json()["id"]).json()
    assert draft["status"] == "ready"
    assert draft["aiModel"] is None
    assert len(calls) == 1  # the AI was asked first
    assert draft["recipe"]["name"] == "Omas Brot"


def test_read_without_ai_is_noted_when_an_ai_could_read_it_again(
    api_client: TestClient, unique_user: TestUser, fake_ai, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(recognize, "ai_model_used", lambda repos, images: AI_MODEL)
    calls = fake_ai("recipe.json")
    clean = post_draft(api_client, unique_user, data={"text": GERMAN}).json()["id"]
    assert "read_without_ai" in kinds(get_draft(api_client, unique_user, clean).json())
    own = post_draft(api_client, unique_user, data={"text": EXPORT}).json()["id"]
    assert "read_without_ai" not in kinds(get_draft(api_client, unique_user, own).json())  # Kochheft's own format
    assert calls == []

    response = api_client.post(f"{DRAFTS}/{clean}/retry", params={"with_ai": True}, headers=unique_user.token)
    assert response.status_code == 200
    draft = get_draft(api_client, unique_user, clean).json()
    assert (draft["status"], draft["aiModel"]) == ("ready", AI_MODEL)
    assert "read_without_ai" not in kinds(draft)
    assert [call["content"] for call in calls] == [GERMAN.strip()]
    # read by the AI now: a second try has nothing to improve on
    again = api_client.post(f"{DRAFTS}/{clean}/retry", params={"with_ai": True}, headers=unique_user.token)
    assert again.status_code == 409


def test_an_unstructured_text_draft_without_ai_is_not_configured(
    api_client: TestClient, unique_user: TestUser, fake_ai
):
    fake_ai(OpenAINotEnabledException())
    response = post_draft(api_client, unique_user, data={"text": "Heute gab es Kuchen, ihr braucht Mehl und Eier."})
    draft = get_draft(api_client, unique_user, response.json()["id"]).json()
    assert (draft["status"], draft["error"]) == ("failed", "ai_not_configured")


def test_an_unstructured_text_draft_still_asks_the_ai(api_client: TestClient, unique_user: TestUser, fake_ai):
    calls = fake_ai("recipe.json")
    text = "Heute gab es Kuchen, ihr braucht Mehl und Eier, dann backen."
    response = post_draft(api_client, unique_user, data={"text": text})
    assert get_draft(api_client, unique_user, response.json()["id"]).json()["status"] == "ready"
    assert [call["content"] for call in calls] == [text]


@pytest.mark.parametrize(
    ("text", "language"),
    [(GERMAN, "German"), ("Ingredients:\n- 2 eggs\nMethod:\n1. Mix.", "English"), ("Kuchen mit 2 Eiern", None)],
)
def test_the_headings_tell_the_language(text: str, language: str | None):
    assert caption_language(text) == language


def test_a_caption_in_another_language_than_the_recipe_language_goes_to_the_ai(
    api_client: TestClient, unique_user: TestUser, fake_ai, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(get_kh_settings(), "recipe_language", "English")  # the AI translates the German caption
    calls = fake_ai("recipe.json")
    response = post_draft(api_client, unique_user, data={"text": GERMAN})
    assert get_draft(api_client, unique_user, response.json()["id"]).json()["status"] == "ready"
    assert [call["translate_language"] for call in calls] == ["English"]


def test_a_caption_already_in_the_recipe_language_is_read_by_the_parser_without_ai(
    api_client: TestClient, unique_user: TestUser, fake_ai, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(get_kh_settings(), "recipe_language", "German")
    fake_ai(OpenAINotEnabledException())  # not translated, so the parser can stand in for the missing AI
    response = post_draft(api_client, unique_user, data={"text": GERMAN})
    assert get_draft(api_client, unique_user, response.json()["id"]).json()["status"] == "ready"


def test_a_recipe_without_yield_gets_four_servings_and_a_warning(
    api_client: TestClient, unique_user: TestUser, fake_ai
):
    fake_ai(OpenAINotEnabledException())
    text = "Omas Kuchen\n\nZutaten:\n200 g Mehl\n2 Eier\n\nZubereitung:\n1. Alles verrühren."
    draft = get_draft(
        api_client, unique_user, post_draft(api_client, unique_user, data={"text": text}).json()["id"]
    ).json()
    assert (draft["recipe"]["recipeServings"], draft["recipe"]["recipeYieldQuantity"]) == (4, 4)
    kinds = [w["kind"] for w in draft["warnings"]]
    assert "servings_guessed" in kinds
    assert "no_steps" not in kinds


def test_a_recipe_with_a_yield_keeps_it_and_one_without_steps_is_warned_about(
    api_client: TestClient, unique_user: TestUser, fake_ai
):
    fake_ai("recipe-no-steps.json")
    draft = get_draft(
        api_client, unique_user, post_draft(api_client, unique_user, data={"text": "Salat"}).json()["id"]
    ).json()
    assert draft["recipe"]["recipeServings"] == 4
    kinds = [w["kind"] for w in draft["warnings"]]
    assert "no_steps" in kinds
    assert "servings_guessed" not in kinds


def test_a_yield_in_the_first_step_beats_the_default_servings(api_client: TestClient, unique_user: TestUser, fake_ai):
    # "Für 12 Muffins." as the first step names the yield, so no 4 is guessed
    fake_ai(OpenAINotEnabledException())
    text = "Muffins\n\nZutaten:\n200 g Mehl\n2 Eier\n\nZubereitung:\n1. Für 12 Muffins.\n2. Mehl und Eier verrühren."
    draft = get_draft(
        api_client, unique_user, post_draft(api_client, unique_user, data={"text": text}).json()["id"]
    ).json()
    assert draft["recipe"]["recipeServings"] == 12
    assert "servings_guessed" not in [w["kind"] for w in draft["warnings"]]
