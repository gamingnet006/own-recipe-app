"""KH: the keyword rules that find the 14 EU allergens in ingredient texts (D44), and the per-recipe corrections.
The rules are data in data/rules.json; this module only applies them."""

import json
import re
import unicodedata
from collections.abc import Iterable, Iterator
from functools import cache, lru_cache
from pathlib import Path

from pydantic import UUID4

from mealie.kh.allergens.schemas import ALLERGENS, AllergenHit
from mealie.schema.recipe.recipe_ingredient import RecipeIngredient

RULES_JSON = Path(__file__).parent / "data" / "rules.json"

_NO_ACCENTS = str.maketrans("àáâãèéêëìíîïòóôõùúûç", "aaaaeeeeiiiioooouuuc")
_WORD = re.compile(r"[^\W\d_]+")
# What parts the foods of a line: brackets, commas, colons and dashes between spaces make sections, words like "oder"
# and "mit" part a section ("half and half" is one food).
_SECTION = re.compile(r"[()\[\],;:]|\s[-–—]\s")
_FOOD = re.compile(
    r"[/+]|(?<!half )(?:&|\band\b)|\b(?:oder|und|mit|alternativ|wahlweise|ersatzweise|beziehungsweise|or|with)\b"
    r"|\b(?:od|bzw)\."
)
# foods that are named but not in it: "ohne Nüsse", "statt Butter", and what the food is for: "Salz für die Nudeln"
_NOT_IN_IT = re.compile(r"\b(?:ohne|statt|anstatt|für (?:den|die|das)|without|instead of|for the)\s+[^\W\d_]+")
# a section of nothing but words like "vegan" or "glutenfrei"
_BARE = re.compile(
    r"(?:(?:vegan|pflanzlich|\w+frei)(?:e[mnrs]?)?|\w+[ -]free|plant[ -]based|non[ -]dairy|eggless|und|and|[&\s.])+"
)


@cache
def _rules() -> dict[str, dict[str, list[str]]]:
    """rules.json: per allergen the words that point to it ("match"), the compounds cut out of the text before
    matching ("except": Buchweizenmehl is no gluten, but Kartoffelbrot still is) and the words that cancel the
    allergen for the food they stand with ("cancel": glutenfrei, vegan). A match starting with "=" must be a whole
    word (the short "ei"); every other is a lowercase substring, which is how German compounds (Dinkelvollkornmehl)
    are found."""
    rules = json.loads(RULES_JSON.read_text(encoding="utf-8"))
    for rule in rules.values():
        for kind in ("match", "except", "cancel"):
            rule[kind] = [_normalized(word) for word in rule[kind]]  # "eiweiß" meets "Eiweiss"
        rule["except"].sort(key=len, reverse=True)  # Buchweizenmehl is cut before Buchweizen
    return rules


def _normalized(text: str) -> str:
    """Lowercase with composed umlauts, "ss" for "ß" and no accents, so "Gemu" + combining diaeresis equals "Gemü",
    "Eiweiss" equals "Eiweiß" and "Creme fraiche" equals "Crème fraîche"."""
    return unicodedata.normalize("NFC", text).lower().replace("ß", "ss").translate(_NO_ACCENTS)


def _has(text: str, words: Iterable[str]) -> bool:
    """Whether TEXT contains one of the rule WORDS (a substring, or a whole word when it starts with "="), both
    normalized."""
    whole = set(_WORD.findall(text))
    return any(word[1:] in whole if word.startswith("=") else word in text for word in words)


def text_has(text: str, key: str) -> bool:
    """Whether TEXT contains the rule word KEY, however the two are written."""
    return _has(_normalized(text), [_normalized(key)])


def foods_in(text: str) -> list[str]:
    """TEXT parted into the foods it names, normalized, so that a word like "vegan" counts for its own food only:
    "Butter oder Pflanzenmargarine" has milk. A section of nothing but such words describes the food right before it
    ("Butter (vegan)") and none further up: a warning too many is better than one too few."""
    foods: list[str] = []
    for section in _SECTION.split(_NOT_IN_IT.sub(" ", _normalized(text))):
        if foods and section.strip() and _BARE.fullmatch(section):
            foods[-1] += f" {section}"
        else:
            foods += [food for food in _FOOD.split(section) if food.strip()]
    return foods


@lru_cache(maxsize=4096)  # the rules are static data and "Butter", "Salz", "Mehl" repeat across hundreds of recipes
def allergens_of_line(text: str) -> frozenset[str]:
    """The allergens an ingredient text probably contains: a keyword matches in one of its foods with the allergen's
    exception compounds cut out (Kokosmilch is no milk, Kakaomilch is), unless a cancel word stands with that food.
    A frozenset, because the result is cached."""
    found = set()
    for food in foods_in(text):
        for allergen, rule in _rules().items():
            cut = food
            for compound in rule["except"]:
                cut = cut.replace(compound, " ")
            if _has(cut, rule["match"]) and not _has(food, rule["cancel"]):
                found.add(allergen)
    return frozenset(found)


def line_text(line: RecipeIngredient) -> tuple[str, str]:
    """An ingredient line as (shown, checked): the text the family sees, and the text the rules read, which is the
    food's name with the note ("Schokolade, mit Haselnüssen") when the line has a food and the shown text otherwise."""
    shown = line.display or line.original_text or ""
    if line.food:
        return shown, f"{line.food.name}, {line.note or ''}"
    if line.referenced_recipe:  # Mealie's display text leaves its name out
        shown = f"{shown} {line.referenced_recipe.name or ''}".strip()
    return shown, shown


def with_sub_recipes(lines: Iterable[RecipeIngredient]) -> Iterator[RecipeIngredient]:
    """LINES, each followed by the lines of the recipe it uses as an ingredient."""
    for line in lines:
        yield line
        if line.referenced_recipe:
            yield from with_sub_recipes(line.referenced_recipe.recipe_ingredient or [])


def line_allergens(line: RecipeIngredient, corrections: dict[UUID4, dict[str, bool]]) -> set[str]:
    """The allergens of an ingredient line; those of a recipe used as an ingredient count, with its CORRECTIONS."""
    found = set(allergens_of_line(line_text(line)[1]))
    if sub := line.referenced_recipe:
        hits = lines_allergens(sub.id, sub.recipe_ingredient or [], corrections)
        found |= {hit.allergen for hit in hits if hit.corrected is not False}
    return found


def lines_allergens(
    recipe_id: UUID4 | None, lines: Iterable[RecipeIngredient], corrections: dict[UUID4, dict[str, bool]]
) -> list[AllergenHit]:
    """The allergens of a recipe's ingredient LINES in spec order with the lines they come from (so a caller that has
    only the lines need not load a whole recipe). CORRECTIONS are by recipe: False keeps the allergen in the list with
    corrected=False (so it can be undone); True adds one the rules did not find."""
    own = corrections.get(recipe_id, {}) if recipe_id else {}
    found_in: dict[str, list[str]] = {}
    for line in lines:
        for allergen in line_allergens(line, corrections):
            found_in.setdefault(allergen, []).append(line_text(line)[0])
    return [
        AllergenHit(allergen=allergen, lines=found_in.get(allergen, []), corrected=own.get(allergen))
        for allergen in ALLERGENS
        if allergen in found_in or allergen in own
    ]
