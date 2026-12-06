"""KH: the steps' ingredients as the views get them on read (D104), one table of recipes: which lines each step uses,
the shares it takes and which lines the review calls unused. Each recipe runs twice: with lines as an import reads
them and as plain text, as the editor saves them."""

from dataclasses import dataclass, field

import pytest

from mealie.kh.amounts.plausibility import unused_ingredients
from mealie.kh.amounts.service import merge_section_titles, steps_on_read
from mealie.kh.i18n.locale import DEFAULT_LOCALE
from mealie.schema.recipe.recipe import RecipeDraft
from mealie.schema.recipe.recipe_ingredient import RecipeIngredient
from mealie.schema.recipe.recipe_step import IngredientReferences, RecipeStep
from mealie.services.parser_services._base import DataMatcher
from tests.kh.amounts.helpers import build_recipe

MILK, EGGS, FLOUR, OIL = "500 ml Milch", "3 Eier", "250 g Mehl", "1 EL Öl zum Anbraten"
PANCAKE = [MILK, EGGS, FLOUR]
REST = "Die restlichen Zutaten unterrühren."
HALF = "Die Hälfte der Milch erwärmen."
SAUCE = ["Für den Teig:", FLOUR, EGGS, "Für die Soße:", MILK, "100 g Zucker"]


@dataclass
class Scenario:
    """A recipe: its LINES and STEPS, the lines each step uses, the shares (step, line) and the unused lines; MANUAL
    are links a person set on a step, by line."""

    lines: list[str]
    steps: list[str]
    links: list[set[str]]
    shares: dict[tuple[int, str], float] = field(default_factory=dict)
    unused: set[str] = field(default_factory=set)
    manual: dict[int, list[str]] = field(default_factory=dict)


SCENARIOS = {
    # names
    "named": Scenario([MILK], ["Milch erhitzen."], [{MILK}]),
    "plural and singular": Scenario([EGGS], ["Ein Ei trennen.", "Die Eier verquirlen."], [{EGGS}, {EGGS}]),
    "singular line, plural step": Scenario(["1 Ei"], ["Die Eier verquirlen."], [{"1 Ei"}]),
    "compound line": Scenario(
        ["400 g Lachsfilets", "200 g Rahmspinat"],
        ["Den Lachs braten.", "Den Spinat erwärmen."],
        [{"400 g Lachsfilets"}, {"200 g Rahmspinat"}],
    ),
    "compound step": Scenario(["200 g Spinat"], ["Den Rahmspinat erwärmen."], [{"200 g Spinat"}]),
    "egg yolk": Scenario([EGGS, "100 g Zucker"], ["Die Eigelbe mit dem Zucker schlagen."], [{EGGS, "100 g Zucker"}]),
    "exact name wins over compound": Scenario(
        ["100 g Butter", "200 ml Buttermilch"],
        ["Die Buttermilch erwärmen.", "Die Butter schmelzen."],
        [{"200 ml Buttermilch"}, {"100 g Butter"}],
    ),
    "short name not inside a word": Scenario(
        ["2 EL Rum", EGGS], ["Den Teig herumdrehen.", "Die Eier unterheben."], [set(), {EGGS}], unused={"2 EL Rum"}
    ),
    "verbs are no compound parts": Scenario(
        ["200 g Schlagsahne", "1 TL Backpulver", EGGS],
        ["Die Eier schlagen.", "Im Ofen backen."],
        [{EGGS}, set()],
        unused={"200 g Schlagsahne", "1 TL Backpulver"},
    ),
    "a part of a compound": Scenario(
        ["100 g Butter", "200 ml Buttermilch"],
        ["Die Hälfte der Buttermilch und die Butter verrühren."],
        [{"100 g Butter", "200 ml Buttermilch"}],
        {(0, "200 ml Buttermilch"): 0.5},
    ),
    "adjective before the name": Scenario(
        ["1 Bund frische Petersilie"], ["Die Petersilie hacken."], [{"1 Bund frische Petersilie"}]
    ),
    # part words
    "half": Scenario([MILK], [HALF], [{MILK}], {(0, MILK): 0.5}),
    "half a pack": Scenario(
        ["1 Packung Milch"],
        ["Eine halbe Packung Milch erwärmen."],
        [{"1 Packung Milch"}],
        {(0, "1 Packung Milch"): 0.5},
    ),
    "a third": Scenario([MILK], ["Ein Drittel der Milch erwärmen."], [{MILK}], {(0, MILK): 0.333}),
    "two thirds": Scenario([MILK], ["Zwei Drittel der Milch erwärmen."], [{MILK}], {(0, MILK): 0.667}),
    "a quarter": Scenario([MILK], ["Ein Viertel der Milch erwärmen."], [{MILK}], {(0, MILK): 0.25}),
    "half in English": Scenario(["500 ml milk"], ["Warm half the milk."], [{"500 ml milk"}], {(0, "500 ml milk"): 0.5}),
    # amounts in the step
    "ml of ml": Scenario([MILK], ["250 ml Milch erwärmen."], [{MILK}], {(0, MILK): 0.5}),
    "ml of l": Scenario(["1 l Milch"], ["500 ml Milch erwärmen."], [{"1 l Milch"}], {(0, "1 l Milch"): 0.5}),
    "g of kg": Scenario(["1 kg Mehl"], ["250 g Mehl sieben."], [{"1 kg Mehl"}], {(0, "1 kg Mehl"): 0.25}),
    "½ l": Scenario(["1 l Milch"], ["½ l Milch erwärmen."], [{"1 l Milch"}], {(0, "1 l Milch"): 0.5}),
    "1/2 l": Scenario(["1 l Milch"], ["1/2 l Milch erwärmen."], [{"1 l Milch"}], {(0, "1 l Milch"): 0.5}),
    "0,5 l": Scenario(["1 l Milch"], ["0,5 l Milch erwärmen."], [{"1 l Milch"}], {(0, "1 l Milch"): 0.5}),
    # the remaining ingredients
    "rest after a half": Scenario(PANCAKE, [HALF, REST], [{MILK}, {*PANCAKE}], {(0, MILK): 0.5, (1, MILK): 0.5}),
    "rest after two halves": Scenario(
        PANCAKE,
        [HALF, "Die andere Hälfte der Milch kalt lassen.", REST],
        [{MILK}, {MILK}, {EGGS, FLOUR}],
        {(0, MILK): 0.5, (1, MILK): 0.5},
    ),
    "rest after an unknown part": Scenario(PANCAKE, ["Etwas Milch erwärmen.", REST], [{MILK}, {*PANCAKE}]),
    "rest after a whole line": Scenario(PANCAKE, ["Die Milch erhitzen.", REST], [{MILK}, {EGGS, FLOUR}]),
    "rest without a line for a purpose": Scenario(
        [*PANCAKE, OIL], ["Die Milch erhitzen.", REST, "Das Öl erhitzen."], [{MILK}, {EGGS, FLOUR}, {OIL}]
    ),
    "hand-written pancakes": Scenario(
        ["1 l Milch", EGGS, FLOUR, OIL],
        ["500 ml Milch mit den Eiern verquirlen.", REST, "Das Öl erhitzen und backen."],
        [{"1 l Milch", EGGS}, {"1 l Milch", FLOUR}, {OIL}],
        {(0, "1 l Milch"): 0.5, (1, "1 l Milch"): 0.5},
    ),
    "rest in English": Scenario(
        ["500 ml milk", "250 g flour", "oil for frying"],
        ["Warm half the milk.", "Add the remaining ingredients."],
        [{"500 ml milk"}, {"500 ml milk", "250 g flour"}],
        {(0, "500 ml milk"): 0.5, (1, "500 ml milk"): 0.5},
    ),
    # all ingredients
    # what is left of a line
    "the remaining milk": Scenario(
        PANCAKE,
        [HALF, "Die restliche Milch dazugeben.", REST],
        [{MILK}, {MILK}, {EGGS, FLOUR}],
        {(0, MILK): 0.5, (1, MILK): 0.5},
    ),
    "the other milk after an amount": Scenario(
        PANCAKE,
        ["250 ml Milch erwärmen.", "Die übrige Milch kalt lassen."],
        [{MILK}, {MILK}],
        {(0, MILK): 0.5, (1, MILK): 0.5},
        unused={EGGS, FLOUR},
    ),
    "the rest of a third": Scenario(
        [MILK],
        ["Ein Drittel der Milch erwärmen.", "Den Rest der Milch kalt lassen."],
        [{MILK}, {MILK}],
        {(0, MILK): 0.333, (1, MILK): 0.667},
    ),
    "the remaining milk in English": Scenario(
        ["500 ml milk"],
        ["Warm half the milk.", "Add the rest of the milk."],
        [{"500 ml milk"}, {"500 ml milk"}],
        {(0, "500 ml milk"): 0.5, (1, "500 ml milk"): 0.5},
    ),
    "the remaining milk after all of it": Scenario(
        [MILK], ["Die Milch erhitzen.", "Die restliche Milch dazugeben."], [{MILK}, {MILK}]
    ),
    "the remaining milk after an unknown part": Scenario(
        [MILK], ["Etwas Milch erwärmen.", "Die restliche Milch dazugeben."], [{MILK}, {MILK}]
    ),
    "all ingredients": Scenario([*PANCAKE, OIL], ["Alle Zutaten verrühren."], [{*PANCAKE}]),
    "everything": Scenario([*PANCAKE, OIL], ["Alles verrühren."], [{*PANCAKE}]),
    "everything to taste": Scenario(PANCAKE, ["Alles abschmecken."], [set()], unused={*PANCAKE}),
    "all for a section, rest for another": Scenario(
        SAUCE,
        ["Alle Zutaten für die Soße verrühren.", "Die restlichen Zutaten für den Teig verkneten."],
        [{MILK, "100 g Zucker"}, {FLOUR, EGGS}],
    ),
    "all for a section, then the rest": Scenario(
        SAUCE, ["Alle Zutaten für die Soße verrühren.", REST], [{MILK, "100 g Zucker"}, {FLOUR, EGGS}]
    ),
    "all for a section in English": Scenario(
        ["For the dough:", "250 g flour", "For the sauce:", "500 ml milk"],
        ["Mix all ingredients for the sauce."],
        [{"500 ml milk"}],
        unused={"250 g flour"},
    ),
    "all for no such section": Scenario(PANCAKE, ["Alle Zutaten für den Teig verrühren."], [{*PANCAKE}]),
    # a person's links and the order of the steps
    "own links stay": Scenario(PANCAKE, ["Milch und Eier verquirlen."], [{MILK}], unused={FLOUR}, manual={0: [MILK]}),
    "half first": Scenario(
        PANCAKE,
        [HALF, "Die Eier verquirlen.", REST],
        [{MILK}, {EGGS}, {MILK, FLOUR}],
        {(0, MILK): 0.5, (2, MILK): 0.5},
    ),
    "half second": Scenario(
        PANCAKE,
        ["Die Eier verquirlen.", HALF, REST],
        [{EGGS}, {MILK}, {MILK, FLOUR}],
        {(1, MILK): 0.5, (2, MILK): 0.5},
    ),
}


def recipe_of(german: DataMatcher, scenario: Scenario, as_text: bool) -> RecipeDraft:
    """The scenario's recipe with lines read like an import reads them, or AS_TEXT like the editor saves them, the
    headings as section titles and a person's links set."""
    if as_text:
        recipe = RecipeDraft(
            name="Testrezept",
            recipe_ingredient=[RecipeIngredient(quantity=0, note=line) for line in scenario.lines],
            recipe_instructions=[RecipeStep(text=text) for text in scenario.steps],
        )
    else:
        recipe = build_recipe(german, scenario.lines, scenario.steps)
    recipe.recipe_ingredient = merge_section_titles(recipe.recipe_ingredient)
    refs = {
        line: ingredient.reference_id
        for line, ingredient in zip(lines_of(scenario), recipe.recipe_ingredient, strict=True)
    }
    for place, own in scenario.manual.items():
        step = (recipe.recipe_instructions or [])[place]
        step.ingredient_references = [IngredientReferences(reference_id=refs[line]) for line in own]
    return recipe


def lines_of(scenario: Scenario) -> list[str]:
    """The scenario's ingredient lines without the headings, which become section titles."""
    return [line for line in scenario.lines if not line.endswith(":")]


@pytest.mark.parametrize("as_text", [False, True], ids=["read", "text"])
@pytest.mark.parametrize("scenario", SCENARIOS.values(), ids=SCENARIOS.keys())
def test_scenario(german: DataMatcher, scenario: Scenario, as_text: bool):
    recipe = recipe_of(german, scenario, as_text)
    names = dict(zip((line.reference_id for line in recipe.recipe_ingredient), lines_of(scenario), strict=True))
    shares, added = steps_on_read(recipe, [], german.units_by_alias, DEFAULT_LOCALE)
    steps = recipe.recipe_instructions or []
    links = [{names[ref.reference_id] for ref in step.ingredient_references} for step in steps]
    for link in added:
        links[link.step].add(names[link.reference_id])
    assert links == scenario.links
    assert {(share.step, names[share.reference_id]): round(share.fraction, 3) for share in shares} == scenario.shares
    # a line typed as text says where its amount stands, so the views show the share in its words ("½ l Milch")
    for share in shares:
        line = names[share.reference_id]
        amount = share.amount
        assert (amount is not None) == as_text, line
        if amount:
            assert line[amount.start : amount.end] == amount.text and amount.quantity == float(line.split()[0])
    # the review's hint reads the recipe with the links the read adds, as a draft has them after its recognition
    for link in added:
        steps[link.step].ingredient_references.append(IngredientReferences(reference_id=link.reference_id))
    by_name = {
        line.food.name if line.food else line.note: names[line.reference_id] for line in recipe.recipe_ingredient
    }
    assert {by_name[warning.name] for warning in unused_ingredients(recipe)} == scenario.unused
