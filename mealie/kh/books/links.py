"""KH: the links in the QR codes of printed recipes (D115). Each is one of Mealie's share tokens without an end, so it
needs no table of its own, and deleting it in the share dialog revokes the printed code. A share link sent to somebody
is such a token too, only with an end; both open the same page."""

from datetime import UTC, datetime

import sqlalchemy as sa
from pydantic import UUID4
from sqlalchemy.orm import Session

from mealie.db.models.recipe.recipe import RecipeModel
from mealie.db.models.recipe.shared import RecipeShareTokenModel
from mealie.repos.all_repositories import get_repositories
from mealie.schema.recipe.recipe import RecipeOut

LASTING = datetime(2999, 12, 31, tzinfo=UTC)  # a printed code must not end after Mealie's 30 days


def recipe_links(session: Session, group_id: UUID4, slugs: list[str]) -> dict[str, UUID4]:
    """The lasting link of each of the group's recipes among SLUGS, made when it is first printed; unknown slugs are
    left out. Commits."""
    recipes = session.execute(
        sa.select(RecipeModel.slug, RecipeModel.id).where(RecipeModel.group_id == group_id, RecipeModel.slug.in_(slugs))
    ).all()
    stored = sa.select(RecipeShareTokenModel).where(
        RecipeShareTokenModel.recipe_id.in_([recipe_id for _, recipe_id in recipes]),
        RecipeShareTokenModel.expires_at == LASTING,
    )
    tokens = {token.recipe_id: token for token in session.execute(stored).scalars()}
    for _, recipe_id in recipes:
        if recipe_id not in tokens:
            tokens[recipe_id] = RecipeShareTokenModel(
                session=session, group_id=group_id, recipe_id=recipe_id, expires_at=LASTING
            )
            session.add(tokens[recipe_id])
    session.commit()  # gives the new ones their ids
    return {slug: tokens[recipe_id].id for slug, recipe_id in recipes}


def linked_page(group_slug: str, token_id: UUID4 | str) -> str:
    """The path of the page behind the link TOKEN_ID, which opens without a login while share links are on."""
    return f"/g/{group_slug}/shared/r/{token_id}"


def linked_recipe(session: Session, token_id: UUID4) -> RecipeOut | None:
    """The recipe behind the link TOKEN_ID as it is now; None once the link or the recipe was deleted."""
    token = get_repositories(session, group_id=None, household_id=None).recipe_share_tokens.get_one(token_id)
    return None if token is None or token.is_expired else token.recipe
