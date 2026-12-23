"""KH: the family cookbook's data access (D43): print settings per cookbook, the own-photo flag per recipe, and the
book's own pictures for cover, back and chapters (D99) in Mealie's data folder, so every backup carries them."""

import re
import shutil
from pathlib import Path
from typing import get_args
from urllib.parse import urlsplit

import sqlalchemy as sa
from pydantic import UUID4
from sqlalchemy.orm import Session

from mealie.core.config import get_app_dirs
from mealie.db.models.household.cookbook import CookBook
from mealie.db.models.recipe.recipe import RecipeModel
from mealie.kh.books.models import KhCookbookPrint, KhRecipeFlags
from mealie.kh.books.schemas import BookSettings, Font
from mealie.kh.drafts.files import WEBP_QUALITY, prepare_original
from mealie.kh.features.settings import get_kh_settings

IMAGE_NAME = re.compile(r"^(cover|back|chapter-[a-z0-9-]{1,40})$")  # the only names a book picture can have
_FONT_PATH = "/api/kh/print/fonts/"
_FONT_FILE = re.compile(rf"(?:{'|'.join(get_args(Font))})-(?:400|700)\.woff2")  # regular and bold of each font
FONTS_DIR = Path(__file__).parent / "fonts"


def book_dir(cookbook_id: UUID4 | str) -> Path:
    """Folder of one cookbook's own pictures."""
    return get_app_dirs().DATA_DIR / "kh" / "books" / str(cookbook_id)


def image_path(cookbook_id: UUID4 | str, name: str) -> Path:
    """Where the picture NAME (cover, back or chapter-<id>) lies; ValueError("name") for any other name."""
    if not IMAGE_NAME.fullmatch(name):
        raise ValueError("name")
    return book_dir(cookbook_id) / f"{name}.webp"


def font_file(name: str) -> Path | None:
    """The file of the book font NAME ("lora-700.woff2", D105), or None for any other name."""
    return FONTS_DIR / name if _FONT_FILE.fullmatch(name) else None


def local_font(url: str) -> Path | None:
    """The book font behind a URL of the print CSS, or None; host and query are ignored, so a link never leaves the
    server."""
    path = urlsplit(url).path
    return font_file(path.removeprefix(_FONT_PATH)) if path.startswith(_FONT_PATH) else None


def store_image(cookbook_id: UUID4 | str, name: str, data: bytes) -> None:
    """Checks the picture like a draft photo and stores it as WebP; ValueError("name"/"too_large"/"not_an_image")."""
    path = image_path(cookbook_id, name)
    image = prepare_original(data, get_kh_settings().draft_max_image_mb)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="WEBP", quality=WEBP_QUALITY)


def delete_print_settings(session: Session, cookbook_id: UUID4) -> None:
    """Deletes a deleted cookbook's print settings; SQLite in Mealie checks no foreign keys, so the cascade is not
    enough. Commits."""
    session.execute(sa.delete(KhCookbookPrint).where(KhCookbookPrint.cookbook_id == cookbook_id))
    session.commit()
    shutil.rmtree(book_dir(cookbook_id), ignore_errors=True)  # its own pictures (D99)


def delete_flags(session: Session, recipe_ids: list[UUID4]) -> None:
    """Deletes the flags of deleted recipes, for the same reason. Commits."""
    session.execute(sa.delete(KhRecipeFlags).where(KhRecipeFlags.recipe_id.in_(recipe_ids)))
    session.commit()


def rename_recipe(session: Session, group_id: UUID4, old: str, new: str) -> None:
    """Follows a recipe's new slug in the settings of the group's books, which name recipes by it, so the recipe keeps
    its servings, photo, layout and chapter there. Commits."""
    if old == new:
        return
    rows = session.execute(
        sa.select(KhCookbookPrint)
        .join(CookBook, CookBook.id == KhCookbookPrint.cookbook_id)
        .where(CookBook.group_id == group_id)
    ).scalars()
    for row in rows:
        settings = BookSettings.model_validate(row.settings)
        settings.recipes = {new if slug == old else slug: own for slug, own in settings.recipes.items()}
        settings.cover = new if settings.cover == old else settings.cover
        for chapter in settings.chapters or []:
            chapter.recipes = [new if slug == old else slug for slug in chapter.recipes]
        row.settings = settings.model_dump(mode="json")
    session.commit()


def own_photo_slugs(session: Session, group_id: UUID4, slugs: list[str]) -> dict[str, bool]:
    """For each of the group's recipes among SLUGS, whether its photo is marked as ours; unknown slugs are left out."""
    rows = session.execute(
        sa.select(RecipeModel.slug, KhRecipeFlags.own_photo)
        .outerjoin(KhRecipeFlags, KhRecipeFlags.recipe_id == RecipeModel.id)
        .where(RecipeModel.group_id == group_id, RecipeModel.slug.in_(slugs))
    ).all()
    return {slug: bool(own) for slug, own in rows}


def set_own_photo(session: Session, recipe_id: UUID4, own_photo: bool) -> None:
    """Sets or creates the recipe's own-photo flag. Commits."""
    row = session.execute(sa.select(KhRecipeFlags).where(KhRecipeFlags.recipe_id == recipe_id)).scalar_one_or_none()
    if row is None:
        row = KhRecipeFlags(session=session, recipe_id=recipe_id)
        session.add(row)
    row.own_photo = own_photo
    session.commit()


def _print_row(session: Session, cookbook_id: UUID4) -> KhCookbookPrint | None:
    """The cookbook's stored row, if it has one."""
    return session.execute(
        sa.select(KhCookbookPrint).where(KhCookbookPrint.cookbook_id == cookbook_id)
    ).scalar_one_or_none()


def _only_own_photos(session: Session, group_id: UUID4, settings: BookSettings) -> BookSettings:
    """SETTINGS with the photo switched off for every recipe not marked as ours (D43 F4); a recipe photo on the cover
    needs the same mark (D99)."""
    cover_slug = settings.cover if settings.cover not in (None, "own") else None
    ours = own_photo_slugs(session, group_id, [*settings.recipes, *([cover_slug] if cover_slug else [])])
    return settings.model_copy(
        update={
            "recipes": {
                slug: recipe.model_copy(update={"photo": recipe.photo and ours.get(slug, False)})
                for slug, recipe in settings.recipes.items()
            },
            "cover": None if cover_slug and not ours.get(cover_slug, False) else settings.cover,
        }
    )


def load_settings(session: Session, group_id: UUID4, cookbook_id: UUID4) -> BookSettings:
    """The cookbook's stored print settings, or the defaults when it has none. A photo whose own-photo flag was
    removed after saving is off, as on saving."""
    row = _print_row(session, cookbook_id)
    return _only_own_photos(session, group_id, BookSettings.model_validate(row.settings)) if row else BookSettings()


def save_settings(session: Session, group_id: UUID4, cookbook_id: UUID4, settings: BookSettings) -> BookSettings:
    """Stores the settings and returns them as stored: a photo is only allowed for a recipe marked as ours,
    so the others come back with photo off. Commits."""
    stored = _only_own_photos(session, group_id, settings)
    data = stored.model_dump(mode="json")
    row = _print_row(session, cookbook_id)
    if row is None:
        session.add(KhCookbookPrint(session=session, cookbook_id=cookbook_id, settings=data))
    else:
        row.settings = data
    session.commit()
    return stored
