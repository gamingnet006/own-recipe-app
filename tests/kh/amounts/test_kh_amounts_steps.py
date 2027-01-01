"""KH: tests for amounts in the step text (v0.2 plan 2, task 5, A2, D19): an ingredient's amount or a part of it is
linked where the step names it, other numbers stay free, links follow an edited text, and the review can unlink."""

from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from mealie.kh.amounts.schemas import StepAmountOut
from mealie.kh.amounts.steps import link_all_steps, link_quantities, link_steps, name_stems, recheck_link
from mealie.kh.books.service import set_own_photo
from mealie.kh.features.settings import get_kh_settings
from mealie.schema.recipe.recipe_ingredient import RecipeIngredient
from mealie.services.parser_services._base import DataMatcher
from tests.kh.amounts.helpers import AMOUNTS, amounts_of, approve, approved, build_recipe, recognized
from tests.utils import api_routes
from tests.utils.fixture_schemas import TestUser


def links(german: DataMatcher, lines: list[str], steps: list[str]) -> list[tuple[int, int, str, float]]:
    """The links found in STEPS, as (start, end, text, fraction)."""
    found = link_quantities(build_recipe(german, lines, steps), german.units_by_alias)
    return [(link.start, link.end, link.text, round(link.fraction, 3)) for link in found]


def shares(german: DataMatcher, lines: list[str], steps: list[str]) -> list[tuple[int, str, float]]:
    """The shares STEPS take of LINES where not the whole line, as (step, line's name, fraction)."""
    recipe = build_recipe(german, lines, steps)
    link_steps(recipe, german.units_by_alias)
    found = link_all_steps(recipe, link_quantities(recipe, german.units_by_alias), german.units_by_alias)
    names = {line.reference_id: line.food.name if line.food else line.note for line in recipe.recipe_ingredient}
    return [(share.step, names[share.reference_id], round(share.fraction, 3)) for share in found]


PANCAKE = ["500 ml Milch", "3 Eier", "250 g Mehl"]
REST = "Die restlichen Zutaten unterrühren."


def test_a_part_and_the_rest_get_shares(german: DataMatcher):
    for first in ("Die Hälfte der Milch mit den Eiern verquirlen.", "250 ml Milch mit den Eiern verquirlen."):
        assert shares(german, PANCAKE, [first, REST]) == [(0, "Milch", 0.5), (1, "Milch", 0.5)], first
    assert shares(german, PANCAKE, ["Ein Drittel des Mehls mit der Milch verrühren.", REST]) == [
        (0, "Mehl", 0.333),
        (1, "Mehl", 0.667),
    ]
    assert shares(german, PANCAKE, ["Zwei Drittel des Mehls unterheben.", REST])[0] == (0, "Mehl", 0.667)
    english = ["500 ml milk", "250 g flour"]
    assert shares(german, english, ["Whisk half of the milk.", "Add the remaining ingredients."]) == [
        (0, "milk", 0.5),
        (1, "milk", 0.5),
    ]


def test_no_share_for_a_whole_or_vague_part(german: DataMatcher):
    # "etwas Milch" leaves an unknown rest: the remaining step takes the whole line, as before
    assert shares(german, PANCAKE, ["Etwas Milch erwärmen.", REST]) == []
    assert shares(german, PANCAKE, ["Die Milch mit den Eiern verquirlen.", REST]) == []


def test_two_halves_use_up_a_line(german: DataMatcher):
    steps = ["Die Hälfte der Milch erwärmen.", "Die andere Hälfte der Milch kalt lassen.", REST]
    recipe = build_recipe(german, PANCAKE, steps)
    link_steps(recipe, german.units_by_alias)
    link_all_steps(recipe, [], german.units_by_alias)
    milk = recipe.recipe_ingredient[0].reference_id
    assert milk not in [ref.reference_id for ref in (recipe.recipe_instructions or [])[2].ingredient_references]


def test_the_views_get_the_shares(api_client: TestClient, unique_user: TestUser):
    # worked out from the steps as they are, so an edit that drops the part drops the share
    slug = api_client.post("/api/recipes", json={"name": f"Pfannkuchen {uuid4()}"}, headers=unique_user.token).json()
    recipe = api_client.get(f"/api/recipes/{slug}", headers=unique_user.token).json()
    milk, eggs, flour = (str(uuid4()) for _ in range(3))
    recipe["recipeIngredient"] = [
        {"note": note, "referenceId": ref} for note, ref in (("Milch", milk), ("Eier", eggs), ("Mehl", flour))
    ]
    recipe["recipeInstructions"] = [
        {"text": "Die Hälfte der Milch mit den Eiern verquirlen.", "ingredientReferences": [{"referenceId": milk}]},
        {"text": REST, "ingredientReferences": [{"referenceId": milk}, {"referenceId": flour}]},
    ]
    recipe = api_client.put(f"/api/recipes/{slug}", json=recipe, headers=unique_user.token).json()
    found = amounts_of(api_client, unique_user, recipe)["stepShares"]
    assert [(share["step"], share["referenceId"], share["fraction"]) for share in found] == [
        (0, milk, 0.5),
        (1, milk, 0.5),
    ]
    recipe["recipeInstructions"][0]["text"] = "Die Milch mit den Eiern verquirlen."
    recipe = api_client.put(f"/api/recipes/{slug}", json=recipe, headers=unique_user.token).json()
    assert amounts_of(api_client, unique_user, recipe)["stepShares"] == []


def test_a_visitor_gets_the_amounts_by_the_share_link(
    api_client: TestClient, unique_user: TestUser, german: DataMatcher, fake_ai, monkeypatch: pytest.MonkeyPatch
):
    """Without a login the page behind a share link shows ranges and the amounts in the steps like the family's."""
    recipe = approved(api_client, unique_user, fake_ai)
    token = api_client.post(api_routes.shared_recipes, json={"recipeId": recipe["id"]}, headers=unique_user.token)
    url = f"{AMOUNTS}/shared/{token.json()['id']}"
    guest = TestClient(api_client.app)  # the shared client keeps the cookies of every login
    amounts = guest.get(url).json()
    assert amounts["extras"] and amounts["stepAmounts"]
    assert amounts == amounts_of(api_client, unique_user, recipe)
    assert guest.get(f"{AMOUNTS}/{recipe['id']}").status_code == 401  # by its id only for the family
    assert guest.get(f"{AMOUNTS}/shared/{uuid4()}").status_code == 404
    monkeypatch.setattr(get_kh_settings(), "share_links", False)
    assert guest.get(url).status_code == 404


def test_a_picture_is_no_word_of_its_step(api_client: TestClient, unique_user: TestUser):
    """The name and the tip of a drawing (D120) or the file name of a photo link no ingredient and name no share."""
    slug = api_client.post("/api/recipes", json={"name": f"Biskuit {uuid4()}"}, headers=unique_user.token).json()
    recipe = api_client.get(f"/api/recipes/{slug}", headers=unique_user.token).json()
    eggs, flour = str(uuid4()), str(uuid4())
    recipe["recipeIngredient"] = [{"note": "Eier", "referenceId": eggs}, {"note": "Mehl", "referenceId": flour}]
    drawing = '<img src="/kh-steps/separate-eggs.svg" alt="Eier trennen" title="Die Hälfte der Eier."/>'
    photo = f'<img src="/api/media/recipes/{recipe["id"]}/assets/Mehl.jpg" height="100%" width="100%"/>'
    texts = (f"Alles vorbereiten.\n\n{drawing}", f"Gut rühren.\n\n{photo}", f"Die Eier unterheben.\n\n{drawing}")
    recipe["recipeInstructions"] = [{"text": text} for text in texts]
    recipe = api_client.put(f"/api/recipes/{slug}", json=recipe, headers=unique_user.token).json()
    amounts = amounts_of(api_client, unique_user, recipe)
    assert [(link["step"], link["referenceId"]) for link in amounts["stepLinks"]] == [(2, eggs)]
    assert amounts["stepShares"] == []


@pytest.mark.parametrize("ours", [False, True])
def test_a_visitors_amounts_stand_where_the_page_shows_them(
    api_client: TestClient, unique_user: TestUser, german: DataMatcher, fake_ai, ours: bool
):
    """A photo inside a step's text is cut out for a visitor unless it is ours, so the amounts after it move up."""
    recipe = approved(api_client, unique_user, fake_ai)
    linked = amounts_of(api_client, unique_user, recipe)["stepAmounts"][0]
    step = recipe["recipeInstructions"][linked["step"]]
    step["text"] = f"![Teig](/api/media/teig.webp) 🔥 {step['text']}"
    recipe = api_client.put(f"/api/recipes/{recipe['slug']}", json=recipe, headers=unique_user.token).json()
    set_own_photo(unique_user.repos.session, UUID(recipe["id"]), ours)
    token = api_client.post(api_routes.shared_recipes, json={"recipeId": recipe["id"]}, headers=unique_user.token)
    guest = TestClient(api_client.app)
    page = guest.get(f"/api/recipes/shared/{token.json()['id']}").json()
    amounts = guest.get(f"{AMOUNTS}/shared/{token.json()['id']}").json()["stepAmounts"]
    assert ("![Teig]" in page["recipeInstructions"][linked["step"]]["text"]) is ours
    assert amounts
    for link in amounts:
        assert page["recipeInstructions"][link["step"]]["text"][link["start"] : link["end"]] == link["text"]


def linked_names(german: DataMatcher, lines: list[str], steps: list[str]) -> list[list[str]]:
    """The names of the lines each step is linked to after the links by name and "alle Zutaten"."""
    recipe = build_recipe(german, lines, steps)
    link_steps(recipe, german.units_by_alias)
    link_all_steps(recipe, [], german.units_by_alias)
    names = {line.reference_id: line.food.name if line.food else line.note for line in recipe.recipe_ingredient}
    return [
        [names[ref.reference_id] for ref in step.ingredient_references] for step in recipe.recipe_instructions or []
    ]


def test_all_and_rest_skip_lines_for_a_purpose(german: DataMatcher):
    # "Öl zum Anbraten" is no part of the batter; a step naming the oil still links it
    lines = [*PANCAKE, "1 EL Öl zum Anbraten"]
    batter, fry = "Alle Zutaten zu einem Teig verrühren.", "Öl in der Pfanne erhitzen."
    assert linked_names(german, lines, [batter, fry]) == [["Milch", "Ei", "Mehl"], ["Öl zum Anbraten"]]
    assert linked_names(german, lines, ["Die Milch mit den Eiern verquirlen.", REST]) == [["Milch", "Ei"], ["Mehl"]]
    assert shares(german, lines, ["Die Hälfte der Milch erwärmen.", REST]) == [(0, "Milch", 0.5), (1, "Milch", 0.5)]
    english = ["500 ml milk", "oil for frying", "parsley, to serve"]
    assert linked_names(german, english, ["Mix all ingredients."]) == [["milk"]]


def test_the_views_get_links_of_an_edited_all_step(api_client: TestClient, unique_user: TestUser):
    # a step edited after saving to "alle Zutaten" gets its lines on read, not stored (D104), without the frying oil
    slug = api_client.post("/api/recipes", json={"name": f"Crêpes {uuid4()}"}, headers=unique_user.token).json()
    recipe = api_client.get(f"/api/recipes/{slug}", headers=unique_user.token).json()
    notes = ["250 ml Milch", "2 Eier", "125 g Mehl", "1 EL Öl zum Anbraten"]
    refs = [str(uuid4()) for _ in notes]
    recipe["recipeIngredient"] = [{"note": note, "referenceId": ref} for note, ref in zip(notes, refs, strict=True)]
    recipe["recipeInstructions"] = [{"text": "Den Teig ruhen lassen."}, {"text": "In der Pfanne backen."}]
    recipe = api_client.put(f"/api/recipes/{slug}", json=recipe, headers=unique_user.token).json()
    assert amounts_of(api_client, unique_user, recipe)["stepLinks"] == []
    recipe["recipeInstructions"][0]["text"] = "Alle Zutaten zu einem Teig verrühren."
    recipe = api_client.put(f"/api/recipes/{slug}", json=recipe, headers=unique_user.token).json()
    amounts = amounts_of(api_client, unique_user, recipe)
    assert [(link["step"], link["referenceId"]) for link in amounts["stepLinks"]] == [(0, ref) for ref in refs[:3]]
    assert amounts["stepShares"] == []
    saved = api_client.get(f"/api/recipes/{slug}", headers=unique_user.token).json()
    assert saved["recipeInstructions"][0]["ingredientReferences"] == []  # computed, not stored


def test_whole_amount_is_linked(german: DataMatcher):
    assert links(german, ["250 g Mehl"], ["250 g Mehl unterrühren."]) == [(0, 5, "250 g", 1)]


def test_parts_are_linked(german: DataMatcher):
    assert links(german, ["250 g Mehl"], ["Die Hälfte, 125 g Mehl, zuerst"]) == [(12, 17, "125 g", 0.5)]
    assert links(german, ["250 g Mehl"], ["83 g Mehl"]) == [(0, 4, "83 g", 0.333)]


def test_egg_parts_are_linked(german: DataMatcher):
    # v1.3: "2 Eigelbe" uses the eggs too, so it scales with them (Grießpudding at more servings)
    steps = ["2 Eigelbe verrühren.", "2 Eiweiß steif schlagen.", "1 Eidotter dazu."]
    found = link_quantities(build_recipe(german, ["2 Eier"], steps), german.units_by_alias)
    assert [(link.step, link.text, round(link.fraction, 3)) for link in found] == [
        (0, "2", 1),
        (1, "2", 1),
        (2, "1", 0.5),
    ]


def test_egg_parts_of_a_plural_name():
    # review: a line named "Eier" (no seeded food) still links "2 Eigelbe": the parts join the stem, not the word
    assert "eigelb" in name_stems(RecipeIngredient(quantity=2, note="Eier, frisch"))


def test_other_compounds_stay_free(german: DataMatcher):
    # only the egg parts join the name; "2 Eierlikör" is no part of the eggs
    assert links(german, ["2 Eier"], ["2 Eierlikör dazu."]) == []


def test_same_amount_twice(german: DataMatcher):
    # Review focus 5: each place gets its own link
    found = links(german, ["100 g Zucker"], ["100 g Zucker hier, 100 g Zucker dort"])
    assert [start for start, *_ in found] == [0, 19]


def test_other_numbers_stay_free(german: DataMatcher):
    steps = [
        "Bei 180 Grad 30 Minuten backen.",
        "250 ml Mehl dazu.",
        "2-3 EL Zucker darüber.",
        "200 g Butter schmelzen.",
    ]
    assert links(german, ["250 g Mehl", "2 EL Zucker"], steps) == []


@pytest.mark.parametrize("words", ["Bio-Zitronen", "große Bio-Zitronen", "Bio\u2011Zitronen"])
def test_recheck_keeps_a_number_before_a_hyphenated_name(words: str):
    link = StepAmountOut(step=0, start=0, end=1, text="2", reference_id=uuid4(), fraction=1)
    lemons = RecipeIngredient(quantity=2, note="Zitronen")
    assert recheck_link(f"2 {words} abreiben.", link, lemons) == link
    assert recheck_link("2 Minuten, Zitronen dazu.", link, lemons) is None  # the number belongs to the minutes


def test_recheck_follows_the_text():
    flour = RecipeIngredient(note="Mehl")
    link = StepAmountOut(step=0, start=0, end=5, text="250 g", reference_id=uuid4(), fraction=1)
    assert recheck_link("250 g Mehl unterrühren.", link, flour) == link
    moved = recheck_link("Zuerst: 250 g Mehl unterrühren.", link, flour)
    assert moved is not None and (moved.start, moved.end) == (8, 13)
    assert recheck_link("Mehl unterrühren.", link, flour) is None
    assert recheck_link("1250 g Mehl unterrühren.", link, flour) is None  # not part of another number
    assert recheck_link("200–250 g Mehl unterrühren.", link, flour) is None  # nor one end of a range
    # also where the old place now sits inside another number
    added = link.model_copy(update={"start": 4, "end": 9})
    assert recheck_link("Ad 1250 g Mehl", added, flour) is None
    # two places: the one nearest the old start
    later = link.model_copy(update={"start": 20, "end": 25})
    nearest = recheck_link("X 250 g Mehl und dann 250 g Mehl", later, flour)
    assert nearest is not None and nearest.start == 22


@pytest.mark.parametrize(
    ("text", "start"),
    [
        ("Zuerst 2 Eier trennen.", 7),
        ("2 große Eier trennen.", 0),
        ("2 Eigelbe verrühren.", 0),
        ("2 Minuten rühren.", None),  # the eggs are gone, the time is no amount of them
        ("2 Minuten rühren, dann 2 Eier zugeben.", 23),
        ("Alles 2 Minuten. Eier trennen.", None),
        ("2–3 Eier trennen.", None),
        ("2,5 Eier trennen.", None),
    ],
)
def test_a_number_without_a_unit_stays_with_its_ingredient(text: str, start: int | None):
    link = StepAmountOut(step=0, start=0, end=1, text="2", reference_id=uuid4(), fraction=1)
    moved = recheck_link(text, link, RecipeIngredient(note="Eier"))
    assert (moved.start if moved else None) == start


def test_an_amount_in_a_picture_keeps_no_link(api_client: TestClient, unique_user: TestUser, german, fake_ai):
    """The tip of a drawing may name an amount the step itself names no more (D120)."""
    recipe = approved(api_client, unique_user, fake_ai)
    step = recipe["recipeInstructions"][0]
    drawing = '<img src="/kh-steps/sift.svg" title="2 EL auf einmal."/>'
    step["text"] = f"{step['text'].replace('2 EL', 'Etwas')}\n\n{drawing}"
    recipe = api_client.put(f"/api/recipes/{recipe['slug']}", json=recipe, headers=unique_user.token).json()
    assert [link["text"] for link in amounts_of(api_client, unique_user, recipe)["stepAmounts"]] == ["250 g"]


def test_editing_a_recipe_rechecks_the_links(
    api_client: TestClient, unique_user: TestUser, german: DataMatcher, fake_ai
):
    recipe = approved(api_client, unique_user, fake_ai)
    assert [(link["start"], link["text"]) for link in amounts_of(api_client, unique_user, recipe)["stepAmounts"]] == [
        (0, "250 g"),
        (15, "2 EL"),
    ]
    recipe["recipeInstructions"][0]["text"] = "Zuerst: " + recipe["recipeInstructions"][0]["text"]
    recipe = api_client.put(f"/api/recipes/{recipe['slug']}", json=recipe, headers=unique_user.token).json()
    assert [link["start"] for link in amounts_of(api_client, unique_user, recipe)["stepAmounts"]] == [8, 23]
    recipe["recipeIngredient"] = recipe["recipeIngredient"][1:]  # without the Mehl line
    recipe = api_client.put(f"/api/recipes/{recipe['slug']}", json=recipe, headers=unique_user.token).json()
    assert [link["text"] for link in amounts_of(api_client, unique_user, recipe)["stepAmounts"]] == ["2 EL"]


def test_review_can_unlink(api_client: TestClient, unique_user: TestUser, german: DataMatcher, fake_ai):
    recipe = approved(api_client, unique_user, fake_ai, linkedSteps=[])
    assert amounts_of(api_client, unique_user, recipe)["stepAmounts"] == []


def test_unknown_link_indices_are_refused(api_client: TestClient, unique_user: TestUser, german: DataMatcher, fake_ai):
    draft = recognized(api_client, unique_user, fake_ai)
    assert approve(api_client, unique_user, draft, linkedSteps=[99]).status_code == 422


def test_moving_a_step_moves_its_links(api_client: TestClient, unique_user: TestUser, german: DataMatcher, fake_ai):
    # Review focus 3: the editor sends the steps with their old IDs in the new order; Mealie saves new IDs
    recipe = approved(api_client, unique_user, fake_ai)
    recipe["recipeInstructions"].reverse()
    recipe = api_client.put(f"/api/recipes/{recipe['slug']}", json=recipe, headers=unique_user.token).json()
    assert {link["step"] for link in amounts_of(api_client, unique_user, recipe)["stepAmounts"]} == {2}
    # a bulk change (tags) writes new step IDs too, but leaves the places
    tag = api_client.post("/api/organizers/tags", json={"name": "Mengen"}, headers=unique_user.token).json()
    bulk = {"recipes": [recipe["slug"]], "tags": [tag]}
    assert api_client.post("/api/recipes/bulk-actions/tag", json=bulk, headers=unique_user.token).status_code == 200
    assert {link["step"] for link in amounts_of(api_client, unique_user, recipe)["stepAmounts"]} == {2}


def test_editing_a_line_drops_its_amounts(api_client: TestClient, unique_user: TestUser, german: DataMatcher, fake_ai):
    # Review focus 3: range end, fixed mark and step links belong to a line's amount; a new amount or unit drops them
    recipe = approved(api_client, unique_user, fake_ai)
    lines = recipe["recipeIngredient"]
    mehl, zucker, oel = lines[0]["referenceId"], lines[1]["referenceId"], lines[4]["referenceId"]
    lines[0]["quantity"] = 300  # 250 g Mehl → 300 g
    lines[1]["quantity"] = 4  # 2–3 EL Zucker → 4 EL
    lines[4]["quantity"] = 2  # etwas Öl → 2
    recipe = api_client.put(f"/api/recipes/{recipe['slug']}", json=recipe, headers=unique_user.token).json()
    amounts = amounts_of(api_client, unique_user, recipe)
    left = {extra["referenceId"] for extra in amounts["extras"]} | {
        link["referenceId"] for link in amounts["stepAmounts"]
    }
    assert not left & {mehl, zucker, oel}
    assert amounts["extras"]  # the Prise keeps its mark


def test_a_new_unit_drops_the_links(api_client: TestClient, unique_user: TestUser, german: DataMatcher, fake_ai):
    recipe = approved(api_client, unique_user, fake_ai)
    recipe["recipeIngredient"][0]["unit"] = recipe["recipeIngredient"][1]["unit"]  # 250 g Mehl → 250 EL
    recipe = api_client.put(f"/api/recipes/{recipe['slug']}", json=recipe, headers=unique_user.token).json()
    assert [link["text"] for link in amounts_of(api_client, unique_user, recipe)["stepAmounts"]] == ["2 EL"]


def test_a_hand_written_recipe_gets_its_steps_lines_and_shares_on_read(api_client: TestClient, unique_user: TestUser):
    # written in the editor, never read as a draft: names and amounts in the steps still link and share (D104)
    slug = api_client.post("/api/recipes", json={"name": f"Pfannkuchen {uuid4()}"}, headers=unique_user.token).json()
    recipe = api_client.get(f"/api/recipes/{slug}", headers=unique_user.token).json()
    notes = ["1 l Milch", "3 Eier", "250 g Mehl", "1 EL Öl zum Anbraten"]
    refs = [str(uuid4()) for _ in notes]
    recipe["recipeIngredient"] = [{"note": note, "referenceId": ref} for note, ref in zip(notes, refs, strict=True)]
    recipe["recipeInstructions"] = [
        {"text": "500 ml Milch mit den Eiern verquirlen."},
        {"text": "Die restlichen Zutaten unterrühren."},
        {"text": "Das Öl erhitzen und backen."},
    ]
    recipe = api_client.put(f"/api/recipes/{slug}", json=recipe, headers=unique_user.token).json()
    amounts = amounts_of(api_client, unique_user, recipe)
    links = {(link["step"], link["referenceId"]) for link in amounts["stepLinks"]}
    milk, eggs, flour, oil = refs
    assert links == {(0, milk), (0, eggs), (1, milk), (1, flour), (2, oil)}
    shares = {(share["step"], share["referenceId"]): share["fraction"] for share in amounts["stepShares"]}
    assert shares == {(0, milk): 0.5, (1, milk): 0.5}
    # the line is text, so each share says where its amount stands for the views ("½ l Milch")
    assert {(share["amount"]["text"], share["amount"]["quantity"]) for share in amounts["stepShares"]} == {("1 l", 1)}
