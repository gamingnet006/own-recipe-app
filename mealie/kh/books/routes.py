"""KH: the family cookbook's routes under /api/kh (D43): print settings per cookbook, the own-photo flag per recipe,
and what the QR code of a printed recipe opens (D115)."""

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response
from pydantic import UUID4
from sqlalchemy.orm import Session

from mealie.core.dependencies import try_get_current_user
from mealie.core.root_logger import get_logger
from mealie.db.db_setup import generate_session
from mealie.kh.addons.service import addon_enabled
from mealie.kh.books.links import linked_page, linked_recipe, recipe_links
from mealie.kh.books.schemas import BookPdf, BookSettings, PrintLinks, RecipeFlags
from mealie.kh.books.service import (
    font_file,
    image_path,
    load_settings,
    own_photo_slugs,
    save_settings,
    set_own_photo,
    store_image,
)
from mealie.kh.features.settings import get_kh_settings
from mealie.kh.features.visitor import is_visitor
from mealie.kh.i18n.messages import request_locale, say
from mealie.repos.all_repositories import get_repositories
from mealie.routes._base import BaseUserController, controller
from mealie.routes._base.routers import UserAPIRouter
from mealie.schema.cookbook import CookBookOut
from mealie.schema.recipe.recipe import RecipeOut
from mealie.schema.response import ErrorResponse
from mealie.schema.user.user import PrivateUser
from mealie.services.recipe.recipe_service import RecipeService
from mealie.services.urls import recipe_url

router = UserAPIRouter()
public_router = APIRouter()  # printed codes: no login, and they outlive the add-on's switch
logger = get_logger()

GONE_PAGE = """<!doctype html><html lang="{lang}"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{text}</title><p>{text}</p></html>"""


@public_router.get("/print/r/{token_id}", response_class=Response)
def open_print_code(
    token_id: UUID4,
    request: Request,
    session: Session = Depends(generate_session),
    user: PrivateUser | None = Depends(try_get_current_user),
) -> Response:
    """Where the QR code of a printed recipe leads (D115), so codes on paper follow every change: the family to the
    recipe's own page, a visitor to the one without a login while the recipe's household has share links on, else to
    the recipe's own page too, which asks for the login."""
    recipe = linked_recipe(session, token_id)
    if recipe is None:
        locale = request_locale(session, None, request)
        page = GONE_PAGE.format(lang=locale, text=say("print_code_gone", locale))
        return HTMLResponse(page, status.HTTP_404_NOT_FOUND)
    group = get_repositories(session, group_id=None, household_id=None).groups.get_one(recipe.group_id)
    if is_visitor(user, recipe) and addon_enabled(session, recipe.household_id, "share_links"):
        return RedirectResponse(linked_page(group.slug, token_id))
    return RedirectResponse(recipe_url(group.slug, recipe.slug, base_url=""))


@controller(router)
class KhBooksController(BaseUserController):
    """Book settings and flags of the user's group."""

    def _cookbook(self, cookbook_id: UUID4) -> CookBookOut:
        """The group's cookbook, from any household (Mealie lets everyone read them); 404 for others."""
        cookbook = get_repositories(self.session, group_id=self.group_id, household_id=None).cookbooks.get_one(
            cookbook_id
        )
        if cookbook is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, ErrorResponse.respond("Cookbook not found"))
        return cookbook

    def _recipe(self, slug: str) -> RecipeOut:
        """The group's recipe, from any household; 404 for others."""
        recipe = get_repositories(self.session, group_id=self.group_id, household_id=None).recipes.get_one(slug, "slug")
        if recipe is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, ErrorResponse.respond("Recipe not found"))
        return recipe

    @router.get("/cookbooks/{cookbook_id}/print", response_model=BookSettings)
    def get_print(self, cookbook_id: UUID4) -> BookSettings:
        """The cookbook's stored print settings, or the defaults."""
        self._cookbook(cookbook_id)
        return load_settings(self.session, self.group_id, cookbook_id)

    def _cookbook_visible(self, cookbook_id: UUID4) -> bool:
        """Whether the user may see the cookbook (and so its own pictures in a PDF)."""
        try:
            self._cookbook(cookbook_id)
        except HTTPException:
            return False
        return True

    @router.post("/print/pdf", response_class=Response, responses={200: {"content": {"application/pdf": {}}}})
    def print_pdf(self, data: BookPdf, request: Request) -> Response:
        """The book or recipe card as a PDF at its page size (D100), laid out here from the pages the editor shows."""
        from mealie.kh.books.pdf import render_pdf  # noqa: PLC0415 - WeasyPrint is loaded only once a PDF is made

        try:
            pdf = render_pdf(data.html, self._cookbook_visible)
        except Exception as error:
            logger.exception("PDF rendering failed")
            raise HTTPException(
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                say("pdf_failed", request_locale(self.session, self.user.id, request)),
            ) from error
        return Response(pdf, media_type="application/pdf")

    @router.post("/print/links", response_model=dict[str, UUID4])
    def print_links(self, data: PrintLinks) -> dict[str, UUID4]:
        """The link in each recipe's printed QR code (D115), by slug; a recipe keeps its link for every print."""
        return recipe_links(self.session, self.group_id, data.slugs)

    def _own_cookbook(self, cookbook_id: UUID4, request: Request) -> CookBookOut:
        """The cookbook if it belongs to the user's household; 403 for one of another household of the group."""
        cookbook = self._cookbook(cookbook_id)
        if cookbook.household_id != self.household_id:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                say("collection_own_household", request_locale(self.session, self.user.id, request)),
            )
        return cookbook

    @staticmethod
    def _path(cookbook_id: UUID4, name: str):
        """The picture's path; 422 for a name that is not cover, back or chapter-<id>."""
        try:
            return image_path(cookbook_id, name)
        except ValueError as error:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail={"code": "name"}) from error

    @router.put("/cookbooks/{cookbook_id}/print", response_model=BookSettings)
    def put_print(self, cookbook_id: UUID4, data: BookSettings, request: Request) -> BookSettings:
        """Stores the settings, only for the cookbook's own household, and returns them as stored."""
        self._own_cookbook(cookbook_id, request)
        return save_settings(self.session, self.group_id, cookbook_id, data)

    @router.put("/cookbooks/{cookbook_id}/print/images/{name}", status_code=status.HTTP_204_NO_CONTENT)
    async def put_image(self, cookbook_id: UUID4, name: str, request: Request, file: UploadFile = File(...)) -> None:
        """Stores an own picture of the book (D99): cover, back or chapter-<id>; 422 with code "name", "too_large"
        or "not_an_image" stores nothing."""
        self._own_cookbook(cookbook_id, request)
        self._path(cookbook_id, name)
        data = await file.read(get_kh_settings().draft_max_image_mb * 1024 * 1024 + 1)
        try:
            store_image(cookbook_id, name, data)
        except ValueError as error:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail={"code": str(error)}) from error

    @router.get("/print/fonts/{name}")
    def get_font(self, name: str) -> FileResponse:
        """A book font for the preview (D105); the server's PDF reads the same file, so both look alike."""
        file = font_file(name)
        if file is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return FileResponse(file, media_type="font/woff2", headers={"Cache-Control": "max-age=604800"})

    @router.get("/cookbooks/{cookbook_id}/print/images/{name}")
    def get_image(self, cookbook_id: UUID4, name: str) -> FileResponse:
        """An own picture of the book; 404 when there is none."""
        self._cookbook(cookbook_id)
        path = self._path(cookbook_id, name)
        if not path.exists():
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return FileResponse(path, media_type="image/webp")

    @router.delete("/cookbooks/{cookbook_id}/print/images/{name}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_image(self, cookbook_id: UUID4, name: str, request: Request) -> None:
        """Removes an own picture of the book."""
        self._own_cookbook(cookbook_id, request)
        self._path(cookbook_id, name).unlink(missing_ok=True)

    @router.get("/recipes/flags", response_model=dict[str, RecipeFlags])
    def get_flags(self, slugs: str = Query("", description="Comma-separated recipe slugs")) -> dict[str, RecipeFlags]:
        """The flags of the named recipes of the user's group, by slug; unknown slugs are left out."""
        found = own_photo_slugs(self.session, self.group_id, [s for s in slugs.split(",") if s])
        return {slug: RecipeFlags(own_photo=own) for slug, own in found.items()}

    @router.put("/recipes/{slug}/flags", response_model=RecipeFlags)
    def put_flags(self, slug: str, data: RecipeFlags, request: Request) -> RecipeFlags:
        """Sets a recipe's flags, for whoever may edit the recipe."""
        recipe = self._recipe(slug)
        if not RecipeService(self.repos, self.user, self.household, self.translator).can_update([slug]):
            raise HTTPException(
                status.HTTP_403_FORBIDDEN, say("recipe_not_yours", request_locale(self.session, self.user.id, request))
            )
        set_own_photo(self.session, recipe.id, data.own_photo)
        return data
