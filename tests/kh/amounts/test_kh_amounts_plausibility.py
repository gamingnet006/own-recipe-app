"""KH: tests for the review's hints on what looks wrong (v0.2 plan 2, task 7, A6): each hint fires at its limit and
not below it, and a clean recipe gets none."""

from fastapi.testclient import TestClient

from mealie.kh.amounts.plausibility import plausibility_warnings
from mealie.kh.amounts.service import ReadAmounts, read_amounts
from mealie.kh.amounts.steps import link_all_steps, link_quantities, link_steps
from mealie.schema.recipe.recipe import RecipeDraft
from mealie.schema.recipe.recipe_ingredient import RecipeIngredient
from mealie.services.parser_services._base import DataMatcher
from tests.kh.amounts.helpers import build_recipe, recognized
from tests.utils.fixture_schemas import TestUser


def warnings(recipe: RecipeDraft, unparsed: tuple[str, ...] = (), source: str | None = None) -> list[tuple[str, str]]:
    """The hints for RECIPE, as (kind, name)."""
    read = ReadAmounts(extras=[], unparsed=list(unparsed), links=[])
    return [(warning.kind, warning.name) for warning in plausibility_warnings(recipe, read, source)]


def of_kind(found: list[tuple[str, str]], kind: str) -> list[str]:
    """The names of the hints of one kind."""
    return [name for found_kind, name in found if found_kind == kind]


def test_a_clean_recipe_has_no_warnings(german: DataMatcher):
    steps = ["Das Mehl mit den Eiern und dem Salz verrühren.", "Bei 180 °C 45 Minuten backen."]
    recipe = build_recipe(german, ["250 g Mehl", "3 Eier", "1 Prise Salz"], steps)
    recipe.perform_time_seconds = 45 * 60
    assert warnings(recipe) == []


def test_unparsed_lines(german: DataMatcher):
    recipe = build_recipe(german, ["etwas Öl"], ["Mit etwas Öl braten."])
    assert warnings(recipe, unparsed=("eine Handvoll Nüsse",)) == [("amount_unparsed", "eine Handvoll Nüsse")]


def test_a_line_for_a_purpose_needs_no_amount(german: DataMatcher, unique_user: TestUser):
    # "Butter zum Anbraten" without a number is no line Kochheft failed to read; it is fixed, like "etwas Öl"
    notes = ["Butter zum Anbraten", "eine Handvoll Nüsse"]
    recipe = RecipeDraft(name="Testrezept", recipe_ingredient=[RecipeIngredient(note=note) for note in notes])
    read = read_amounts(unique_user.repos, recipe, "de-DE")
    assert read.unparsed == ["eine Handvoll Nüsse"]
    assert [extra.fixed for extra in read.extras] == [True]


def test_unusual_amounts(german: DataMatcher):
    lines = ["6000 g Mehl", "6 kg Kartoffeln", "25 EL Öl", "4 Prisen Salz", "40 Eier", "5000 g Zucker", "20 EL Milch"]
    unusual = of_kind(warnings(build_recipe(german, lines, [])), "amount_unusual")
    assert unusual == ["6000 g Mehl", "6 kg Kartoffeln", "25 EL Öl", "4 Prisen Salz", "40 Eier"]


def test_unusual_times(german: DataMatcher):
    recipe = build_recipe(german, [], [])
    recipe.perform_time_seconds = 25 * 3600
    assert [kind for kind, _ in warnings(recipe)] == ["time_unusual"]
    recipe.perform_time_seconds = 24 * 3600
    assert warnings(recipe) == []


def test_unusual_temperatures(german: DataMatcher):
    steps = ["Bei 350 °C backen.", "Bei 20 °C gehen lassen.", "Bei 350 °F backen.", "Bei 180 °C backen."]
    assert of_kind(warnings(build_recipe(german, [], steps)), "temperature_unusual") == ["350 °C", "20 °C", "350 °F"]


def test_unused_ingredients(german: DataMatcher):
    recipe = build_recipe(german, ["3 Eier", "2 Möhren", "1 TL Zimt"], ["Das Ei schlagen.", "Möhre schälen."])
    assert of_kind(warnings(recipe), "ingredient_unused") == ["Zimt"]


def test_unused_ingredients_match_compound_words(german: DataMatcher):
    # the steps name a part of the ingredient's compound word, or the other way round (seen in a real recipe)
    recipe = build_recipe(
        german,
        ["600 g Lachsfilets TK", "1 Pckg. Rahmspinat", "Knoblauchsalz", "2 Tomaten"],
        ["Den Lachs würfeln.", "Den Spinat auftauen.", "Mit Knoblauch- und Zwiebelsalz würzen."],
    )
    assert of_kind(warnings(recipe), "ingredient_unused") == ["Tomaten"]


def test_a_bare_seasoning_without_amount_is_no_hint(german: DataMatcher):
    # "Pfeffer" or "Salz, Pfeffer" without an amount means "to taste", not a line Kochheft failed to read
    recipe = build_recipe(german, ["250 g Mehl"], ["Das Mehl sieben."])
    lines = ("Pfeffer", "Knoblauchsalz", "Salz, Pfeffer", "eine Handvoll Nüsse")
    assert of_kind(warnings(recipe, unparsed=lines), "amount_unparsed") == ["eine Handvoll Nüsse"]


def test_converted_units(german: DataMatcher):
    recipe = build_recipe(german, ["250 g Mehl"], ["Das Mehl sieben."])
    assert warnings(recipe, source="2 cups flour") == [("units_converted", "cups")]
    assert warnings(recipe) == []


def test_the_review_gets_them(api_client: TestClient, unique_user: TestUser, german: DataMatcher, fake_ai):
    draft = recognized(api_client, unique_user, fake_ai)
    assert ("amount_unparsed", "eine Handvoll Nüsse") in [(w["kind"], w["name"]) for w in draft["warnings"]]


def test_all_and_remaining_ingredients_count_as_used(german: DataMatcher):
    # "die restlichen Zutaten" takes the lines no earlier step names; "alle Zutaten" takes every line
    lines = ["3 Eier", "250 g Mehl", "1 TL Zimt"]
    rest = build_recipe(german, lines, ["Die Eier schlagen.", "Die restlichen Zutaten unterrühren."])
    link_steps(rest, german.units_by_alias)
    link_all_steps(rest, [], german.units_by_alias)
    first, second = (step.ingredient_references for step in rest.recipe_instructions or [])
    assert len(first) == 1 and len(second) == 2  # Mehl and Zimt, not the eggs again
    assert of_kind(warnings(rest), "ingredient_unused") == []
    for text in ("Alle Zutaten verrühren.", "Alles gut vermengen.", "Mix everything."):
        every = build_recipe(german, lines, [text])
        link_all_steps(every, [], german.units_by_alias)
        assert len((every.recipe_instructions or [])[0].ingredient_references) == 3, text
        assert of_kind(warnings(every), "ingredient_unused") == []
    taste = build_recipe(german, lines, ["Alles abschmecken."])  # "alles" alone is no mixing step
    link_all_steps(taste, [], german.units_by_alias)
    assert (taste.recipe_instructions or [])[0].ingredient_references == []


def test_a_line_used_in_part_stays_for_the_remaining_ones(german: DataMatcher):
    # half the milk goes first, so the other half belongs to "die restlichen Zutaten"; the eggs are used up
    lines = ["500 ml Milch", "3 Eier", "250 g Mehl"]
    for first in ("Die Hälfte der Milch mit den Eiern verquirlen.", "250 ml Milch mit den Eiern verquirlen."):
        recipe = build_recipe(german, lines, [first, "Die restlichen Zutaten unterrühren."])
        link_steps(recipe, german.units_by_alias)
        links = link_quantities(recipe, german.units_by_alias)
        link_all_steps(recipe, links, german.units_by_alias)
        rest = (recipe.recipe_instructions or [])[1].ingredient_references
        names = {line.reference_id: line.food.name if line.food else line.note for line in recipe.recipe_ingredient}
        assert sorted(names[ref.reference_id] for ref in rest) == ["Mehl", "Milch"], first


def test_without_steps_no_ingredient_counts_as_unused(german: DataMatcher):
    assert of_kind(warnings(build_recipe(german, ["3 Eier", "250 g Mehl"], [])), "ingredient_unused") == []


def test_a_line_for_a_purpose_is_not_unused(german: DataMatcher):
    # "alle Zutaten" leaves the oil out, and the oil needs no step of its own
    recipe = build_recipe(german, ["250 g Mehl", "1 EL Öl zum Einfetten der Pfanne"], ["Alle Zutaten verrühren."])
    link_all_steps(recipe, [], german.units_by_alias)
    assert of_kind(warnings(recipe), "ingredient_unused") == []
