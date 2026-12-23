"""KH: substitution hints and recipe variants (D44). A rule says: an ingredient text with MATCH that has ALLERGEN can
be replaced by REPLACEMENT. A household's own rules come before the standard ones in data/substitutions.json."""

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

import sqlalchemy as sa
from pydantic import UUID4

from mealie.db.models.recipe import IngredientFoodModel
from mealie.kh.allergens.rules import allergens_of_line, line_allergens, line_text, text_has
from mealie.kh.allergens.schemas import ALLERGEN_NAMES, ALLERGENS, AllergenHit, LineSubstitution
from mealie.kh.allergens.service import corrections_of, set_correction
from mealie.kh.i18n.locale import DEFAULT_LOCALE
from mealie.repos.all_repositories import AllRepositories
from mealie.schema.recipe.recipe import RecipeDraft, RecipeOut
from mealie.schema.recipe.recipe_ingredient import IngredientFoodOut, IngredientFoodSave, RecipeIngredient
from mealie.schema.recipe.request_helpers import RecipeDuplicate
from mealie.services.recipe.recipe_service import RecipeService

SUBSTITUTIONS_JSON = Path(__file__).parent / "data" / "substitutions.json"


@dataclass(frozen=True)
class Substitution:
    """One rule; own says it is a household's own."""

    match: str
    replacement: str
    allergen: str
    own: bool
    lang: str = "de"  # the language of the rule's words: a rule in the person's language comes first


@cache
def standard_rules() -> list[Substitution]:
    """The shipped rules, most specific word first (Paniermehl before Mehl), as written in the file."""
    return [Substitution(**rule, own=False) for rule in json.loads(SUBSTITUTIONS_JSON.read_text(encoding="utf-8"))]


def _plan(
    recipe: RecipeOut, allergens: list[str], own_rules: list[Substitution], locale: str = DEFAULT_LOCALE
) -> list[tuple[int, LineSubstitution]]:
    """For each line (by index) and each of ALLERGENS the line has: the first rule that fits, own rules first, then
    the standard rules in the person's language (so "Pasta" gets a German hint for German and an English one for
    English), then the other language's. Only a line's food is replaced, not its note or a recipe used as one."""
    rules = [*own_rules, *sorted(standard_rules(), key=lambda rule: rule.lang != locale[:2])]
    plan = []
    for index, line in enumerate(recipe.recipe_ingredient):
        if line.referenced_recipe:
            continue
        shown, text = line_text(line)
        text = line.food.name if line.food else text
        found = allergens_of_line(text)
        for allergen in (a for a in allergens if a in found):
            rule = next((r for r in rules if r.allergen == allergen and text_has(text, r.match)), None)
            if rule:
                plan.append((index, LineSubstitution(line=shown, allergen=allergen, replacement=rule.replacement)))
    return plan


def substitutions_for(
    recipe: RecipeOut, hits: list[AllergenHit], own_rules: list[Substitution], locale: str = DEFAULT_LOCALE
) -> list[LineSubstitution]:
    """A hint per ingredient line and allergen of the recipe (one a correction took out is left out)."""
    allergens = [hit.allergen for hit in hits if hit.corrected is not False]
    return [sub for _, sub in _plan(recipe, allergens, own_rules, locale)]


def _food_named(repos: AllRepositories, group_id: UUID4, name: str) -> IngredientFoodOut:
    """The group's food with this name (case does not matter), created when there is none."""
    food_id = repos.session.execute(
        sa.select(IngredientFoodModel.id).where(
            IngredientFoodModel.group_id == group_id, sa.func.lower(IngredientFoodModel.name) == name.lower()
        )
    ).scalar()
    foods = repos.ingredient_foods
    return (food_id and foods.get_one(food_id)) or foods.create(IngredientFoodSave(name=name, group_id=group_id))


def _removed(repos: AllRepositories, recipe: RecipeOut, plan: dict[int, LineSubstitution]) -> list[str]:
    """The allergens of PLAN no line of the recipe still has once the planned replacements are made (a line without a
    rule, Mozzarella next to Milch, keeps its allergen, as does a note, "Butter" with "oder Sahne"), in app order."""
    corrections = corrections_of(repos.session, recipe)
    left: set[str] = set()
    for i, line in enumerate(recipe.recipe_ingredient):
        if i not in plan:
            left |= line_allergens(line, corrections)
        else:
            left |= allergens_of_line(f"{plan[i].replacement}, {line.note or ''}" if line.food else plan[i].replacement)
    return [a for a in ALLERGENS if a in {sub.allergen for sub in plan.values()} and a not in left]


def variant_name(name: str, removed: list[str], locale: str) -> str:
    """The name of a variant: "Kuchen (ohne Milch, Ei)" in German, "Cake (without milk, eggs)" in English."""
    if locale.startswith("en"):
        return f"{name} (without {', '.join(ALLERGEN_NAMES['en-US'][a].lower() for a in removed)})"
    return f"{name} (ohne {', '.join(ALLERGEN_NAMES['de-DE'][a] for a in removed)})"


def save_variant(
    service: RecipeService,
    repos: AllRepositories,
    recipe: RecipeOut,
    hits: list[AllergenHit],
    allergens: list[str],
    own_rules: list[Substitution],
    locale: str = DEFAULT_LOCALE,
) -> RecipeOut:
    """Saves a copy of RECIPE named "<Name> (ohne <allergens>)" ("(without ...)" in English, see variant_name) whose
    lines with one of ALLERGENS use the replacement food; quantity and unit stay. A line without a food carries its
    text in the note, so the note is replaced. The name lists only the allergens the copy really has no more, and the
    corrections that added an allergen go along.
    ValueError when no line can be replaced or no allergen is gone. The original is not touched."""
    present = [hit.allergen for hit in hits if hit.corrected is not False and hit.allergen in allergens]
    plan: dict[int, LineSubstitution] = {}
    for index, sub in _plan(recipe, present, own_rules, locale):
        plan.setdefault(index, sub)  # one replacement per line
    if not plan:
        raise ValueError("No ingredient line can be replaced")
    removed = _removed(repos, recipe, plan)
    if not removed:
        raise ValueError("The replacements leave every chosen allergen in the recipe")

    new = service.duplicate_one(recipe.slug, RecipeDuplicate(name=variant_name(recipe.name or "", removed, locale)))
    lines = list(new.recipe_ingredient)
    for index, sub in plan.items():
        lines[index] = _replaced(lines[index], sub.replacement, repos, recipe.group_id)
    new.recipe_ingredient = lines
    saved = service.update_one(new.slug, RecipeDraft.model_validate(new.model_dump()))
    for hit in hits:
        if hit.corrected is True and hit.allergen not in removed:
            set_correction(repos.session, saved.id, hit.allergen, True)
    return saved


def _replaced(line: RecipeIngredient, replacement: str, repos: AllRepositories, group_id: UUID4) -> RecipeIngredient:
    """LINE with the replacement food (or note, for a line without a food) and its display text made anew."""
    if line.food:
        change: dict[str, Any] = {"food": _food_named(repos, group_id, replacement).model_dump()}
    else:
        change = {"note": replacement}
    return RecipeIngredient.model_validate({**line.model_dump(), **change, "display": ""})
