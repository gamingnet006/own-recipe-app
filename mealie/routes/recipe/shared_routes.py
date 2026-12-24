from zipfile import ZipFile

from fastapi import APIRouter, Depends
from pydantic import UUID4
from sqlalchemy.orm.session import Session
from starlette.background import BackgroundTask
from starlette.responses import FileResponse

from mealie.core.dependencies import get_temporary_zip_path, try_get_current_user
from mealie.core.root_logger import get_logger
from mealie.db.db_setup import generate_session
from mealie.kh.addons.service import require_household_share_links
from mealie.kh.features.settings import require_share_links
from mealie.kh.features.visitor import clear_for_visitor, is_visitor
from mealie.repos.all_repositories import get_repositories
from mealie.routes._base.permissions import not_found
from mealie.schema.recipe import RecipeOut
from mealie.schema.recipe.recipe_image_types import RecipeImageTypes
from mealie.schema.user.user import PrivateUser

router = APIRouter()

logger = get_logger()


# KH: public recipe by token only with KH_SHARE_LINKS=true and the household's add-on switch (D46)
@router.get(
    "/shared/{token_id}",
    response_model=RecipeOut,
    dependencies=[Depends(require_share_links), Depends(require_household_share_links)],
)
def get_shared_recipe(
    token_id: UUID4,
    session: Session = Depends(generate_session),
    user: PrivateUser | None = Depends(try_get_current_user),
) -> RecipeOut:
    db = get_repositories(session, group_id=None, household_id=None)

    token_summary = db.recipe_share_tokens.get_one(token_id)
    if token_summary and token_summary.is_expired:
        try:
            db.recipe_share_tokens.delete(token_id)
            session.commit()
        except Exception:
            logger.exception(f"Failed to delete expired token {token_id}")
            session.rollback()
        token_summary = None

    if token_summary is None:
        raise not_found("Token Not Found")

    recipe = token_summary.recipe
    # KH: a visitor with the link gets the recipe, but nothing about the family and no photo that is not ours
    if is_visitor(user, recipe):
        clear_for_visitor(session, recipe)

    return recipe


@router.get("/shared/{token_id}/zip", response_class=FileResponse)
def get_shared_recipe_as_zip(
    token_id: UUID4,
    session: Session = Depends(generate_session),
    user: PrivateUser | None = Depends(try_get_current_user),
) -> FileResponse:
    """Get a recipe and its original image as a Zip file"""

    # KH: Mealie's recipe download comes here too, signed in, and works without share links; nobody else gets past them
    if user is None:
        require_share_links()
        require_household_share_links(token_id, session)

    recipe = get_shared_recipe(token_id=token_id, session=session, user=user)
    # KH: a visitor's recipe has no photo that is not ours, and then an id for which no folder must be made
    image_asset = recipe.image_dir.joinpath(RecipeImageTypes.original.value) if recipe.image else None

    with get_temporary_zip_path(auto_unlink=False) as temp_path:
        with ZipFile(temp_path, "w") as myzip:
            myzip.writestr(f"{recipe.slug}.json", recipe.model_dump_json())

            if image_asset and image_asset.is_file():
                myzip.write(image_asset, arcname=image_asset.name)

        return FileResponse(
            temp_path, filename=f"{recipe.slug}.zip", background=BackgroundTask(temp_path.unlink, missing_ok=True)
        )
