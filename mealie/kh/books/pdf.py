"""KH: the book as a PDF from the server (D100), so every device gets the chosen page size, iPad and Safari too. The
browser sends the book's pages as the preview renders them; WeasyPrint lays them out with the same print CSS. Only
photos of recipes and their steps and the book's own pictures (straight from the data folder), Kochheft's book fonts and
drawings and the symbols inside the print CSS are read; nothing else is fetched."""

import mimetypes
import re
import threading
from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

from PIL import ImageFile
from weasyprint import HTML
from weasyprint.urls import URLFetcher, URLFetcherResponse

from mealie.core.config import get_app_settings
from mealie.kh.books.service import image_path, local_font
from mealie.routes.media.media_recipe import ImageType
from mealie.schema.recipe.recipe import RecipeOut

# WeasyPrint's import turns this on for the whole app; the photo checks of the intake refuse a cut-off picture
ImageFile.LOAD_TRUNCATED_IMAGES = False

_UUID = r"[0-9a-fA-F-]{36}"
_RECIPE_IMAGE = re.compile(rf"^/api/media/recipes/(?P<id>{_UUID})/images/(?P<file>[a-z-]+\.webp)$")
_STEP_PHOTO = re.compile(rf"^/api/media/recipes/(?P<id>{_UUID})/assets/(?P<file>[\w-]+\.(?:jpe?g|png|webp|gif))$")
_DRAWING = re.compile(r"^/kh-steps/[a-z-]+\.svg$")  # Kochheft's own (D120), among the files of the app itself
_BOOK_IMAGE = re.compile(rf"^/api/kh/cookbooks/(?P<id>{_UUID})/print/images/(?P<name>[a-z0-9-]+)$")
_BASE_URL = "http://kochheft.invalid/"  # relative links resolve against it; it is never fetched
_render_lock = threading.Lock()  # one book at a time, so a Raspberry Pi is not asked for two at once


def local_image(url: str, cookbook_visible: Callable[[UUID], bool]) -> Path | None:
    """The file behind an image URL of the book, or None: a photo of a recipe or of a step, a drawing of Kochheft, or an
    own picture of a cookbook the user may see. Host and query are ignored, so a link never leaves the server."""
    path = urlsplit(url).path
    if match := _RECIPE_IMAGE.match(path):
        if match["file"] not in {kind.value for kind in ImageType}:
            return None
        return RecipeOut.directory_from_id(UUID(match["id"])) / "images" / match["file"]
    if match := _STEP_PHOTO.match(path):
        return RecipeOut.directory_from_id(UUID(match["id"])) / "assets" / match["file"]
    if _DRAWING.match(path):
        return Path(get_app_settings().STATIC_FILES) / path.removeprefix("/")
    if match := _BOOK_IMAGE.match(path):
        cookbook_id = UUID(match["id"])
        try:
            return image_path(cookbook_id, match["name"]) if cookbook_visible(cookbook_id) else None
        except ValueError:  # not cover, back or chapter-<id>
            return None
    return None


class _LocalImages(URLFetcher):
    """WeasyPrint's fetcher limited to local_image, local_font and drawings written into the CSS (the symbols of D119);
    anything else fails, and WeasyPrint leaves it out with a warning."""

    def __init__(self, cookbook_visible: Callable[[UUID], bool]):
        super().__init__()
        self._cookbook_visible = cookbook_visible

    def fetch(self, url, headers=None):
        """The image's or font's bytes; a refused or missing one raises, as WeasyPrint expects."""
        if url.startswith("data:image/svg+xml,"):
            return super().fetch(url, headers)
        file = local_font(url) or local_image(url, self._cookbook_visible)
        if file is None or not file.is_file():
            raise PermissionError(f"not a picture or font of this book: {url[:200]}")
        content_type = mimetypes.guess_type(file.name)[0] or ""
        return URLFetcherResponse(url, body=file.read_bytes(), headers={"Content-Type": content_type})


def render_pdf(html: str, cookbook_visible: Callable[[UUID], bool]) -> bytes:
    """The PDF of HTML (a whole document with its print CSS and @page rule)."""
    with _render_lock:
        return HTML(string=html, base_url=_BASE_URL, url_fetcher=_LocalImages(cookbook_visible)).write_pdf()
