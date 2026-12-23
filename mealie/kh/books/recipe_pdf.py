"""KH: one recipe as a PDF for the QR code of a printed recipe (D115), laid out by Mealie's PDF service. Mealie writes
plain text with its own amounts; here the recipe gets them as Kochheft shows them."""

import re

import sqlalchemy as sa
from pydantic import UUID4
from sqlalchemy.orm import Session

from mealie.kh.amounts.models import KhIngredientExtra
from mealie.kh.books.service import own_photo_slugs
from mealie.kh.i18n.locale import Locale
from mealie.lang.providers import get_locale_provider
from mealie.schema.recipe.recipe import RecipeOut
from mealie.schema.recipe.recipe_ingredient import IngredientFoodCreate, RecipeIngredient
from mealie.schema.recipe.recipe_notes import RecipeNote
from mealie.schema.recipe.recipe_step import RecipeStep
from mealie.services.recipe.recipe_pdf_service import RecipePdfRenderer

# What the recipe page renders and plain text would show as signs: pictures and HTML tags, links, emphasis, headings
_MARKUP = [
    (re.compile(r"!\[[^\]]*\]\([^)]*\)|</?[a-z][^>]*>", re.IGNORECASE), ""),
    (re.compile(r"\[([^\]]+)\]\([^)]+\)"), r"\1"),
    (re.compile(r"(\*\*|__|\*)(?=\S)(.+?)(?<=\S)\1"), r"\2"),
    (re.compile(r"^#{1,6}\s+", re.MULTILINE), ""),
]


def plain(text: str | None) -> str:
    """TEXT without its markup, for a page that shows every sign as written."""
    text = text or ""
    for pattern, kept in _MARKUP:
        text = pattern.sub(kept, text)
    return text.strip()


def ingredient_text(line: RecipeIngredient, upper: float | None, locale: Locale) -> str:
    """LINE as Kochheft shows it, UPPER being its range's end: Mealie's own text knows no range ("2–3 EL"), no decimal
    comma and no name of a linked recipe."""
    linked = IngredientFoodCreate(name=line.referenced_recipe.name or "") if line.referenced_recipe else None
    shown = line.model_copy(update={"quantity": upper or line.quantity, "food": line.food or linked})
    text = shown._format_display()
    if not line.quantity:
        return text
    amount = shown._format_quantity_for_display()
    rest = text.removeprefix(amount)
    if upper:
        amount = f"{line._format_quantity_for_display()}–{amount}"
    return (amount.replace(".", ",") if locale == "de-DE" else amount) + rest


def recipe_pdf(session: Session, recipe: RecipeOut, locale: Locale) -> RecipePdfRenderer:
    """RECIPE laid out in LOCALE, with its photo only when that is marked as ours, as in every printout (D43)."""
    extras = sa.select(KhIngredientExtra.reference_id, KhIngredientExtra.upper).where(
        KhIngredientExtra.recipe_id == recipe.id
    )
    uppers: dict[UUID4, float | None] = dict(session.execute(extras).all())
    recipe.description = plain(recipe.description)
    for line in recipe.recipe_ingredient:
        line.display = plain(ingredient_text(line, uppers.get(line.reference_id), locale))
    parts: list[RecipeStep | RecipeNote] = [*recipe.recipe_instructions, *recipe.notes]
    for part in parts:
        part.text = plain(part.text)
    ours = own_photo_slugs(session, recipe.group_id, [recipe.slug]).get(recipe.slug, False)
    return RecipePdfRenderer(get_locale_provider(locale), include_images=ours).render_recipe(recipe)
