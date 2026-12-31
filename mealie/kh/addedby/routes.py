"""KH: the route /api/kh/recipes/added-by for the name behind the recipes' names, for the user's group."""

from pydantic import UUID4

from mealie.kh.addedby.service import added_by
from mealie.routes._base import BaseUserController, controller
from mealie.routes._base.routers import UserAPIRouter

router = UserAPIRouter(prefix="/recipes")


@controller(router)
class KhAddedByController(BaseUserController):
    """Who added which recipe."""

    @router.get("/added-by", response_model=dict[UUID4, str])
    def added_by(self) -> dict[UUID4, str]:
        """The short name of who added each recipe of the group, by the recipe's id; one answer for all cards."""
        return added_by(self.session, self.group_id)
