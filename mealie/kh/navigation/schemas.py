"""KH: the answer and request of a person's own side menu (D58), simple view (D79) and bar at the bottom (D116)."""

from typing import Literal

from pydantic import field_validator

from mealie.kh.accent import Accent
from mealie.kh.i18n.locale import Locale
from mealie.schema._mealie import MealieModel

# The entries of the side menu a person may hide, in the menu's order (never recipes or More); the frontend's
# list in kh/app/composables/use-kh-navigation.ts holds the same keys.
HIDEABLE_ENTRIES = ("intake", "shopping", "mealplan", "cookbooks", "finder", "organizers", "timeline")

# What may stand in the bar at the bottom of the phone, and its places before "More", which always comes last; the same
# file of the frontend holds the same keys (BAR_ENTRIES).
BAR_ENTRIES = (
    "recipes",
    "intake",
    "shopping",
    "mealplan",
    "favorites",
    "categories",
    "tags",
    "cookbooks",
    "finder",
    "timeline",
    "tools",
)
BAR_PLACES = 4


class NavigationSettings(MealieModel):
    """The hidden side-menu entries; stored without duplicates, in the menu's order. In a request, simple None keeps
    the stored switch, so a client that only knows the hidden list stays compatible. The same holds for locale: the
    person's chosen language (None: they never chose, follow the device) and the same for accent, the own colour (None:
    the installation's; a request says "installation" to give the own colour up). units is how units show in recipes
    (None: as stored per unit; a request says "default" to go back to that). bar is the own bar at the bottom in the
    person's order (None: the usual one; a request says [] to go back to that)."""

    hidden: list[str]
    simple: bool | None = None
    locale: Locale | None = None
    accent: Accent | Literal["installation"] | None = None
    units: Literal["short", "long", "default"] | None = None
    bar: list[str] | None = None

    @field_validator("hidden")
    @classmethod
    def known_and_ordered(cls, value: list[str]) -> list[str]:
        unknown = [key for key in value if key not in HIDEABLE_ENTRIES]
        if unknown:
            raise ValueError(f"Unknown side menu entry: {', '.join(unknown)}")
        return [key for key in HIDEABLE_ENTRIES if key in value]

    @field_validator("bar")
    @classmethod
    def known_and_few(cls, value: list[str] | None) -> list[str] | None:
        """Every entry of the bar is known, stands there once, and all of them fit."""
        if value is None:
            return None
        entries = list(dict.fromkeys(value))
        if len(entries) > BAR_PLACES or any(key not in BAR_ENTRIES for key in entries):
            raise ValueError(f"The bar takes up to {BAR_PLACES} of: {', '.join(BAR_ENTRIES)}")
        return entries


class SimpleView(MealieModel):
    """The simple-view switch alone, as the admin sets it for another person."""

    simple: bool
