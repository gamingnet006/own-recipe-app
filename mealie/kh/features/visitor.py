"""KH: what a visitor with a share link gets of a recipe: the recipe itself and nothing about the family behind it."""

from uuid import uuid4

from pydantic import BaseModel

# Emptied wherever they stand: names and user names, who has a food or tool at home, what other programs stored
FAMILY_FIELDS = {"comments", "extras", "households_with_ingredient_food", "households_with_tool"}


def clear_family(value: object) -> None:
    """Takes the family out of VALUE, in place, and out of everything inside it: a recipe holds the whole of a linked
    recipe, and each food and tool names households."""
    if isinstance(value, list):
        for item in value:
            clear_family(item)
    elif isinstance(value, BaseModel):
        for name, field in type(value).model_fields.items():
            if name in FAMILY_FIELDS:
                setattr(value, name, field.get_default(call_default_factory=True))
            elif name == "user_id":
                setattr(value, name, uuid4())  # nobody's: the owner's id opens their profile picture without a login
            else:
                clear_family(getattr(value, name))
