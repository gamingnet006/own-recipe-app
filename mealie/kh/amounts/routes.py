"""KH: the amounts' route under /api/kh/amounts (D39): a saved recipe's range ends, fixed lines and step links, for
every member of its group and for visitors with its share link."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import UUID4
from sqlalchemy.orm import Session

from mealie.db.db_setup import generate_session
from mealie.kh.addons.service import require_household_share_links
from mealie.kh.amounts.line import parse_shopping_line
from mealie.kh.amounts.parse import ensure_extra_units
from mealie.kh.amounts.schemas import AmountsOut, ShoppingLineIn, ShoppingLineOut
from mealie.kh.amounts.service import load_amounts
from mealie.kh.books.links import linked_recipe
from mealie.kh.features.settings import require_share_links
from mealie.kh.features.visitor import links_for_visitor
from mealie.kh.i18n.messages import request_locale, say
from mealie.repos.all_repositories import get_repositories
from mealie.routes._base import BaseUserController, controller
from mealie.routes._base.routers import UserAPIRouter
from mealie.schema.response import ErrorResponse
from mealie.services.parser_services._base import DataMatcher

router = UserAPIRouter(prefix="/amounts")
public_router = APIRouter(prefix="/amounts")  # the page behind a share link opens without a login


@public_router.get(
    "/shared/{token_id}",
    response_model=AmountsOut,
    dependencies=[Depends(require_share_links), Depends(require_household_share_links)],
)
def shared_amounts(token_id: UUID4, session: Session = Depends(generate_session)) -> AmountsOut:
    """The amounts of the recipe behind a share link or a printed code (D115), so its page reads like the family's;
    404 once the link is gone or share links are off."""
    recipe = linked_recipe(session, token_id)
    if recipe is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, ErrorResponse.respond("Recipe not found"))
    repos = get_repositories(session, group_id=recipe.group_id, household_id=None)
    amounts = load_amounts(session, recipe, DataMatcher(repos).units_by_alias)
    links_for_visitor(session, recipe, amounts.step_amounts)
    return amounts


@controller(router)
class KhAmountsController(BaseUserController):
    """The amounts of the group's recipes."""

    @router.post("/parse-line", response_model=ShoppingLineOut)
    def parse_line(self, data: ShoppingLineIn, request: Request) -> ShoppingLineOut:
        """A line typed on the shopping page read with the group's units and foods (D60)."""
        repos = get_repositories(self.session, group_id=self.group_id, household_id=None)
        ensure_extra_units(repos)
        matcher = DataMatcher(repos)
        locale = request_locale(self.session, self.user.id, request)
        try:
            line = parse_shopping_line(data.text, matcher.units_by_alias, matcher.foods_by_alias, locale)
        except ValueError:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, ErrorResponse.respond(say("no_article", locale))
            ) from None
        return ShoppingLineOut(
            quantity=line.quantity,
            unit_id=line.unit.id if line.unit else None,
            unit_abbreviation=line.unit_abbreviation,
            food_id=line.food.id if line.food else None,
            name=line.name,
            note=line.note,
        )

    @router.get("/{recipe_id}", response_model=AmountsOut)
    def amounts(self, recipe_id: UUID4) -> AmountsOut:
        """The amounts of a recipe of the user's group, any household; 404 for another group's or an unknown one."""
        repos = get_repositories(self.session, group_id=self.group_id, household_id=None)
        recipe = repos.recipes.get_one(recipe_id, "id")
        if recipe is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, ErrorResponse.respond("Recipe not found"))
        return load_amounts(self.session, recipe, DataMatcher(repos).units_by_alias)
