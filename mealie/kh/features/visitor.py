"""KH: what a visitor with a share link or a printed code gets of a recipe: the recipe itself, nothing about the family
behind it, and photos only where they are marked as ours, as in every printout (D43)."""

import re
from uuid import UUID, uuid4, uuid5

from pydantic import BaseModel
from sqlalchemy.orm import Session

from mealie.kh.amounts.schemas import StepAmountOut
from mealie.kh.books.service import own_photo_slugs
from mealie.schema.recipe.recipe import RecipeDraft, RecipeOut
from mealie.schema.user.user import PrivateUser

# Emptied wherever they stand: names and user names, who has a food or tool at home, what other programs stored
FAMILY_FIELDS = {"comments", "extras", "households_with_ingredient_food", "households_with_tool"}
PHOTO_FIELDS = {"image", "assets"}
PICTURE = re.compile(r"!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])|<img\b[^>]*>", re.IGNORECASE)  # a photo inside a step's text


def is_visitor(user: PrivateUser | None, recipe: RecipeOut) -> bool:
    """Whether USER is nobody from RECIPE's group: not signed in, or only to another group."""
    return user is None or user.group_id != recipe.group_id


def _nobodys_id(recipe_id: UUID) -> UUID:
    """An id in place of RECIPE_ID, at which the recipe's photo opens without a login. The same one every time, so a
    visitor's ticked ingredients stay ticked, and a version 4 like every id here, so the zip can be imported."""
    return UUID(bytes=uuid5(recipe_id, "visitor").bytes, version=4)


def own_photos(session: Session, recipe: RecipeOut | RecipeDraft) -> bool:
    """Whether RECIPE's photos are marked as ours, so a visitor sees them too."""
    if recipe.group_id is None:
        return False
    return own_photo_slugs(session, recipe.group_id, [recipe.slug]).get(recipe.slug, False)


def links_for_visitor(session: Session, recipe: RecipeOut, links: list[StepAmountOut]) -> None:
    """Moves LINKS, in place, to where their amounts stand in the steps a visitor gets: with the photos cut out."""
    if own_photos(session, recipe):
        return
    steps = recipe.recipe_instructions or []
    for link in links:
        before = steps[link.step].text[: link.start] if link.step < len(steps) else ""
        gone = len(before) - len(PICTURE.sub("", before))
        link.start, link.end = link.start - gone, link.end - gone


def clear_for_visitor(session: Session, value: object, photos: bool = False) -> None:
    """Takes out of VALUE, in place, what a visitor must not get, and out of everything inside it: a recipe holds the
    whole of a linked recipe, and each food and tool names households. PHOTOS: those of the recipe around VALUE are
    ours; every recipe goes by its own mark."""
    if isinstance(value, list):
        for item in value:
            clear_for_visitor(session, item, photos)
    if not isinstance(value, BaseModel):
        return
    if isinstance(value, RecipeOut | RecipeDraft):
        photos = own_photos(session, value)
        if value.id and not photos:
            value.id = _nobodys_id(value.id)
    for name, field in type(value).model_fields.items():
        part = getattr(value, name)
        if name in FAMILY_FIELDS or (name in PHOTO_FIELDS and not photos):
            setattr(value, name, field.get_default(call_default_factory=True))
        elif name == "user_id":
            setattr(value, name, uuid4())  # nobody's: the owner's id opens their profile picture without a login
        elif type(part) is str and not photos:
            setattr(value, name, PICTURE.sub("", part))
        else:
            clear_for_visitor(session, part, photos)
