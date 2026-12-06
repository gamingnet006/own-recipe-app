"""KH: what the amounts send and keep (D39), in camelCase like every Mealie answer; the draft keeps the same shapes
under "khAmounts" in its recipe JSON until the approval saves them."""

from pydantic import UUID4, ConfigDict, Field

from mealie.schema._mealie import MealieModel
from mealie.schema.recipe.recipe_ingredient import IngredientUnitOut


class IngredientExtraOut(MealieModel):
    """An ingredient line's range end or its mark that it never scales."""

    model_config = ConfigDict(from_attributes=True)

    reference_id: UUID4
    upper: float | None = None
    fixed: bool = False


class StepAmountOut(MealieModel):
    """An amount in a step's text linked to an ingredient, as a fraction of its amount."""

    model_config = ConfigDict(from_attributes=True)

    step: int  # the step's place in the recipe, from 0
    start: int
    end: int
    text: str
    reference_id: UUID4
    fraction: float = 1


class LineAmountOut(MealieModel):
    """The amount in a text-only line's own text ("1 l" at 0–3 in "1 l Milch") and what it is."""

    start: int
    end: int
    text: str
    quantity: float
    unit: IngredientUnitOut | None = None


class StepShareOut(MealieModel):
    """The share of an ingredient line a step takes where it is not the whole line ("die Hälfte der Milch", and the
    other half in "die restlichen Zutaten"); worked out from the recipe when it is read, not stored. AMOUNT is the
    amount in the line's text when the line is text only ("1 l Milch" typed in the editor), so a view can show the
    share in the line's words."""

    step: int  # the step's place in the recipe, from 0
    reference_id: UUID4
    fraction: float
    amount: LineAmountOut | None = None


class StepLinkOut(MealieModel):
    """A line a saved recipe's step uses without a link of its own: "alle Zutaten" or "die restlichen Zutaten" in a
    text edited after the approval; worked out from the recipe when it is read, not stored."""

    step: int  # the step's place in the recipe, from 0
    reference_id: UUID4


class DraftStepAmount(StepAmountOut):
    """A link found in a draft; the review may unlink it before the approval."""

    linked: bool = True


class DraftAmounts(MealieModel):
    """What a draft carries for its amounts."""

    extras: list[IngredientExtraOut] = []
    step_amounts: list[DraftStepAmount] = []


class AmountsOut(MealieModel):
    """A saved recipe's amounts for the views: range ends, fixed lines, the links in the steps and the shares of the
    lines its steps take, and the lines its steps use without a link of their own."""

    extras: list[IngredientExtraOut] = []
    step_amounts: list[StepAmountOut] = []
    step_shares: list[StepShareOut] = []
    step_links: list[StepLinkOut] = []


class ShoppingLineIn(MealieModel):
    """A line typed on the shopping page."""

    text: str = Field(min_length=1, max_length=200)


class ShoppingLineOut(MealieModel):
    """What the line says: amount, unit and food of the group (ids), the article's name and the rest as note."""

    quantity: float | None = None
    unit_id: UUID4 | None = None
    unit_abbreviation: str | None = None  # a standard unit the group lacks: the client has it ensured
    food_id: UUID4 | None = None
    name: str
    note: str = ""
