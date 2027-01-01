"""KH: the amounts in a recipe's life (D39): read and linked when a draft is recognized, saved with the approval under
the saved recipe's IDs, followed after an edit, read for the views, and deleted with the recipe."""

from dataclasses import dataclass
from typing import Any

import sqlalchemy as sa
from pydantic import UUID4
from sqlalchemy.orm import Session

from mealie.kh.amounts.models import KhIngredientExtra, KhStepAmount
from mealie.kh.amounts.parse import ensure_extra_units, parse_ingredient, section_title
from mealie.kh.amounts.schemas import (
    AmountsOut,
    DraftAmounts,
    DraftStepAmount,
    IngredientExtraOut,
    StepAmountOut,
    StepLinkOut,
    StepShareOut,
)
from mealie.kh.amounts.steps import (
    line_amount,
    link_all_steps,
    link_named_lines,
    link_quantities,
    link_steps,
    recheck_link,
    yield_from_steps,
)
from mealie.kh.i18n.locale import DEFAULT_LOCALE, installation_locale
from mealie.kh.pictures import without_pictures
from mealie.repos.repository_factory import AllRepositories
from mealie.schema.recipe.recipe import RecipeDraft, RecipeOut
from mealie.schema.recipe.recipe_ingredient import IngredientFoodOut, IngredientUnitOut, RecipeIngredient
from mealie.schema.recipe.recipe_step import RecipeStep
from mealie.services.parser_services._base import DataMatcher


@dataclass
class ReadAmounts:
    """What reading a recipe's lines found beyond Mealie's fields, the lines without an amount, and the amounts in the
    steps linked to a line."""

    extras: list[IngredientExtraOut]
    unparsed: list[str]
    links: list[DraftStepAmount]


def text_only(ingredient: RecipeIngredient) -> bool:
    """Whether a line is still text, as imports leave it: no quantity, unit or food, but a note."""
    return not ingredient.quantity and not ingredient.unit and not ingredient.food and bool(ingredient.note)


def heading_of(ingredient: RecipeIngredient) -> str | None:
    """The section heading a text-only line without a title is ("Für den Boden:"), else None."""
    return section_title(ingredient.note or "") if text_only(ingredient) and not ingredient.title else None


def merge_section_titles(ingredients: list[RecipeIngredient]) -> list[RecipeIngredient]:
    """Turns heading lines into the title of the next line; a heading before a titled line, another heading or the
    end of the list stays a line."""
    result: list[RecipeIngredient] = []
    index = 0
    while index < len(ingredients):
        ingredient = ingredients[index]
        following = ingredients[index + 1] if index + 1 < len(ingredients) else None
        heading = heading_of(ingredient)
        if heading and following and not following.title and not heading_of(following):
            result.append(following.model_copy(update={"title": heading}))
            index += 2
        else:
            result.append(ingredient)
            index += 1
    return result


def parse_text_lines(
    recipe: RecipeDraft | RecipeOut,
    units: dict[str, IngredientUnitOut],
    foods: dict[str, IngredientFoodOut],
    locale: str,
) -> tuple[list[IngredientExtraOut], list[str]]:
    """Reads the recipe's text-only lines in place with UNITS and FOODS; returns the range ends and fixed marks found
    and the lines without an amount, which stay as they were."""
    extras: list[IngredientExtraOut] = []
    unparsed: list[str] = []
    for index, ingredient in enumerate(recipe.recipe_ingredient):
        if not text_only(ingredient):
            continue
        line = ingredient.note or ""
        parsed = parse_ingredient(line, units, foods, locale)
        if parsed.upper is not None or parsed.fixed:
            extras.append(
                IngredientExtraOut(reference_id=ingredient.reference_id, upper=parsed.upper, fixed=parsed.fixed)
            )
        if parsed.quantity is None:
            if not parsed.fixed:
                unparsed.append(line)
            continue
        changes = {"quantity": parsed.quantity, "unit": parsed.unit, "food": parsed.food, "note": parsed.note}
        # validated anew so Mealie writes the display from the new fields
        recipe.recipe_ingredient[index] = RecipeIngredient.model_validate(
            ingredient.model_dump() | changes | {"original_text": line, "display": ""}
        )
    return extras, unparsed


def read_amounts(repos: AllRepositories, recipe: RecipeDraft | RecipeOut, locale: str | None = None) -> ReadAmounts:
    """Reads the recipe's text-only lines in place, with the group's units and foods, and links the steps' amounts
    to the lines; adds the extra units of the group's language once first. LOCALE says how numbers are written
    ("1,000" is a thousand in English); without one the installation's language counts, else German. A line without
    an amount stays as it was."""
    ensure_extra_units(repos)
    locale = locale or installation_locale(repos.session) or DEFAULT_LOCALE
    yield_from_steps(recipe)
    recipe.recipe_ingredient = merge_section_titles(recipe.recipe_ingredient)
    matcher = DataMatcher(repos)
    extras, unparsed = parse_text_lines(recipe, matcher.units_by_alias, matcher.foods_by_alias, locale)
    link_steps(recipe, matcher.units_by_alias)  # pages read without AI bring no links between steps and ingredients
    links = link_quantities(recipe, matcher.units_by_alias)
    link_all_steps(recipe, links, matcher.units_by_alias)  # "alle Zutaten", "die restlichen Zutaten"
    return ReadAmounts(extras, unparsed, links)


def saved_ids(draft_recipe: dict[str, Any], saved: RecipeOut) -> dict[str, UUID4]:
    """The draft's ingredient IDs mapped to the saved recipe's, by position in the list."""
    pairs = zip(draft_recipe.get("recipeIngredient") or [], saved.recipe_ingredient, strict=False)
    return {str(line.get("referenceId")): ingredient.reference_id for line, ingredient in pairs}


def save_amounts(session: Session, draft_recipe: dict[str, Any], saved: RecipeOut, linked: list[int] | None) -> None:
    """Saves what the draft carries under the saved recipe's IDs; LINKED are the indices of its step links the review
    kept, None keeps those the recognition linked. Commits."""
    amounts = DraftAmounts.model_validate(draft_recipe.get("khAmounts") or {})
    ids = saved_ids(draft_recipe, saved)
    kept = linked if linked is not None else [i for i, link in enumerate(amounts.step_amounts) if link.linked]
    for link in (amounts.step_amounts[i] for i in kept):
        if (reference_id := ids.get(str(link.reference_id))) is not None:
            fields = link.model_dump(include={"step", "start", "end", "text", "fraction"})
            session.add(KhStepAmount(session=session, recipe_id=saved.id, reference_id=reference_id, **fields))
    for extra in amounts.extras:
        if (reference_id := ids.get(str(extra.reference_id))) is not None:
            session.add(
                KhIngredientExtra(
                    session=session,
                    recipe_id=saved.id,
                    reference_id=reference_id,
                    upper=extra.upper,
                    fixed=extra.fixed,
                )
            )
    session.commit()


def added_links(before: RecipeDraft | RecipeOut, after: RecipeDraft | RecipeOut) -> list[StepLinkOut]:
    """The lines the steps of AFTER, a linked copy of BEFORE, use beyond their own links."""
    pairs = enumerate(zip(before.recipe_instructions or [], after.recipe_instructions or [], strict=True))
    return [
        StepLinkOut(step=place, reference_id=ref.reference_id)
        for place, (old, new) in pairs
        for ref in new.ingredient_references
        if ref.reference_id and ref.reference_id not in {own.reference_id for own in old.ingredient_references}
    ]


def load_amounts(session: Session, recipe: RecipeOut, units: dict[str, IngredientUnitOut]) -> AmountsOut:
    """A saved recipe's amounts; the links by step and place, and the shares of the lines its steps take and the lines
    "alle Zutaten" adds to them (D104), worked out from the steps as they are now with the group's UNITS."""
    extras = session.execute(sa.select(KhIngredientExtra).where(KhIngredientExtra.recipe_id == recipe.id)).scalars()
    rows = session.execute(
        sa.select(KhStepAmount)
        .where(KhStepAmount.recipe_id == recipe.id)
        .order_by(KhStepAmount.step, KhStepAmount.start)
    ).scalars()
    steps = [StepAmountOut.model_validate(row) for row in rows]
    shares, links = steps_on_read(recipe, steps, units, installation_locale(session) or DEFAULT_LOCALE)
    return AmountsOut(
        extras=[IngredientExtraOut.model_validate(row) for row in extras],
        step_amounts=steps,
        step_shares=shares,
        step_links=links,
    )


def steps_on_read(
    recipe: RecipeDraft | RecipeOut, stored: list[StepAmountOut], units: dict[str, IngredientUnitOut], locale: str
) -> tuple[list[StepShareOut], list[StepLinkOut]]:
    """The shares of the lines the steps take and the lines they use beyond their own links (D104), worked out on a
    copy of RECIPE as it is now, with its STORED step links and the group's UNITS; nothing is stored. A share of a line
    typed as text carries where the line's amount stands, for the views."""
    linked = recipe.model_copy(deep=True)
    for step in linked.recipe_instructions or []:
        step.text = without_pictures(step.text)
    parse_text_lines(linked, units, {}, locale)  # lines typed as text in the editor ("1 l Milch") get their amount
    link_named_lines(linked, units)  # steps written or changed after saving name their lines too
    # amounts typed into a step after saving ("250 ml Milch") count for the shares; the stored ones win in their step
    places = {link.step for link in stored}
    typed = [link for link in link_quantities(linked, units) if link.step not in places]
    shares = link_all_steps(linked, [*stored, *typed], units)
    read = {line.reference_id: line.quantity for line in linked.recipe_ingredient}
    notes = {line.reference_id: line.note or "" for line in recipe.recipe_ingredient if text_only(line)}
    for share in shares:  # a line typed as text shows a step's share in its own words: "½ l Milch" of "1 l Milch"
        if share.reference_id in notes:
            share.amount = line_amount(notes[share.reference_id], read[share.reference_id], units)
    return shares, added_links(recipe, linked)


def delete_amounts(session: Session, recipe_ids: list[UUID4]) -> None:
    """Deletes the amounts of deleted recipes; SQLite in Mealie checks no foreign keys, so the cascade is not enough.
    Commits."""
    for model in (KhIngredientExtra, KhStepAmount):
        session.execute(sa.delete(model).where(model.recipe_id.in_(recipe_ids)))
    session.commit()


def new_places(before: RecipeOut, sent: list[RecipeStep]) -> dict[int, int]:
    """Where each step of BEFORE stands in SENT, the steps as the editor sent them: they carry the old IDs in the new
    order, while Mealie gives the saved steps new IDs."""
    sent_ids = [step.id for step in sent]
    return {
        old: sent_ids.index(step.id)
        for old, step in enumerate(before.recipe_instructions or [])
        if step.id is not None and step.id in sent_ids
    }


def amount_key(ingredient: RecipeIngredient) -> tuple[float | None, UUID4 | None]:
    """What a line's range end, fixed mark and step links depend on: its quantity and unit."""
    return ingredient.quantity, ingredient.unit.id if ingredient.unit else None


def kept_lines(before: RecipeOut, saved: RecipeOut) -> set[UUID4]:
    """The lines of SAVED that BEFORE had with the same quantity and unit."""
    old = {ingredient.reference_id: amount_key(ingredient) for ingredient in before.recipe_ingredient}
    return {
        i.reference_id
        for i in saved.recipe_ingredient
        if i.reference_id in old and old[i.reference_id] == amount_key(i)
    }


def recheck_amounts(session: Session, before: RecipeOut, sent: list[RecipeStep], saved: RecipeOut) -> None:
    """Follows an edit of a recipe from BEFORE to SAVED: a link moves with its step and its text or goes, and links
    and extras of a line that is gone or has a new quantity or unit go too ("2–3 EL" edited to 4 EL). Commits."""
    places = new_places(before, sent)
    texts = [without_pictures(step.text) for step in saved.recipe_instructions or []]
    references = kept_lines(before, saved)
    lines = {line.reference_id: line for line in saved.recipe_ingredient if line.reference_id in references}
    rows = session.execute(sa.select(KhStepAmount).where(KhStepAmount.recipe_id == saved.id)).scalars().all()
    for row in rows:
        place, line = places.get(row.step), lines.get(row.reference_id)
        moved = None
        if place is not None and line is not None and place < len(texts):
            moved = recheck_link(texts[place], StepAmountOut.model_validate(row), line)
        if moved is None or place is None:
            session.delete(row)
        else:
            row.step, row.start, row.end = place, moved.start, moved.end
    session.execute(
        sa.delete(KhIngredientExtra).where(
            KhIngredientExtra.recipe_id == saved.id, KhIngredientExtra.reference_id.not_in(references)
        )
    )
    session.commit()
