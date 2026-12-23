"""KH: the allergen routes under /api/kh (D44): a recipe's allergens with corrections, the "Ich vertrage nicht"
profile, the warnings for the viewer's household, substitution rules and variants."""

from fastapi import Depends, HTTPException, Request, status
from pydantic import UUID4

from mealie.kh.addons.guards import require_addon
from mealie.kh.allergens.profile import (
    household_members,
    household_warnings,
    load_allergies,
    save_allergies,
    warnings_for,
)
from mealie.kh.allergens.rules import lines_allergens
from mealie.kh.allergens.schemas import (
    AllergenCorrectionIn,
    AllergenHit,
    AllergenProfile,
    AllergenReport,
    SubstitutionIn,
    SubstitutionOut,
    VariantIn,
    VariantOut,
    allergen_key,
)
from mealie.kh.allergens.service import (
    add_rule,
    corrections_by_recipe,
    corrections_of,
    delete_rule,
    group_ingredient_lines,
    household_rules,
    set_correction,
)
from mealie.kh.allergens.substitutions import Substitution, save_variant, substitutions_for
from mealie.kh.i18n.messages import request_locale, say
from mealie.repos.all_repositories import get_repositories
from mealie.routes._base import BaseUserController, controller
from mealie.routes._base.routers import UserAPIRouter
from mealie.schema.recipe.recipe import RecipeOut
from mealie.schema.response import ErrorResponse
from mealie.services.recipe.recipe_service import RecipeService

router = UserAPIRouter()


@controller(router)
class KhAllergensController(BaseUserController):
    """Allergens of the recipes of the user's group and the user's own list."""

    def _recipe(self, slug: str) -> RecipeOut:
        """The group's recipe, from any household; 404 for others."""
        recipe = get_repositories(self.session, group_id=self.group_id, household_id=None).recipes.get_one(slug, "slug")
        if recipe is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, ErrorResponse.respond("Recipe not found"))
        return recipe

    def _hits(self, recipe: RecipeOut) -> list[AllergenHit]:
        """The recipe's allergens, with the family's corrections."""
        return lines_allergens(recipe.id, recipe.recipe_ingredient, corrections_of(self.session, recipe))

    def _own_rules(self) -> list[Substitution]:
        """The viewer's household's own substitution rules, as rules."""
        return [
            Substitution(row.match, row.replacement, row.allergen, own=True)
            for row in household_rules(self.session, self.household_id)
        ]

    @router.get("/recipes/{slug}/allergens", response_model=AllergenReport)
    def get_allergens(self, slug: str, request: Request) -> AllergenReport:
        """The allergens of any recipe of the user's group (also another household's), with their source lines and
        the warnings for the user's own household."""
        recipe = self._recipe(slug)
        hits = self._hits(recipe)
        return AllergenReport(
            hits=hits,
            warnings=household_warnings(self.session, self.household_id, hits),
            substitutions=substitutions_for(
                recipe, hits, self._own_rules(), request_locale(self.session, self.user.id, request)
            ),
        )

    @router.put("/recipes/{slug}/allergens/{allergen}", response_model=AllergenCorrectionIn)
    def put_correction(
        self, slug: str, allergen: str, data: AllergenCorrectionIn, request: Request
    ) -> AllergenCorrectionIn:
        """Corrects one allergen of a recipe (present None clears it), for whoever may edit the recipe."""
        try:
            allergen_key(allergen)
        except ValueError as e:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, ErrorResponse.respond(str(e))) from e
        recipe = self._recipe(slug)
        if not RecipeService(self.repos, self.user, self.household, self.translator).can_update([slug]):
            raise HTTPException(
                status.HTTP_403_FORBIDDEN, say("recipe_not_yours", request_locale(self.session, self.user.id, request))
            )
        set_correction(self.session, recipe.id, allergen, data.present)
        return data

    @router.get("/users/self/allergies", response_model=AllergenProfile)
    def get_allergies(self) -> AllergenProfile:
        """The allergens the user cannot have."""
        return AllergenProfile(allergens=load_allergies(self.session, self.user.id))

    @router.put("/users/self/allergies", response_model=AllergenProfile)
    def put_allergies(self, data: AllergenProfile) -> AllergenProfile:
        """Stores the user's list and returns it as stored (no duplicates, in the app's order)."""
        save_allergies(self.session, self.user.id, data.allergens)
        return data

    @router.get("/allergens/warnings", response_model=dict[str, list[str]])
    def get_warnings(self) -> dict[str, list[str]]:
        """For every recipe of the group with a warning for the user's household: its slug and the allergens
        concerned. ponytail: computed on request from the ingredient lines of all recipes (no full recipes loaded,
        the rules cached per line text); cache the result when a group passes about 5,000 recipes."""
        members = household_members(self.session, self.household_id)
        if not members:
            return {}
        found = {}
        recipes = group_ingredient_lines(self.session, self.group_id)
        corrections = corrections_by_recipe(self.session, [recipe_id for recipe_id, _, _ in recipes])
        for recipe_id, slug, lines in recipes:
            warnings = warnings_for(members, lines_allergens(recipe_id, lines, corrections))
            if warnings:
                found[slug] = [w.allergen for w in warnings]
        return found

    @router.get(
        "/substitutions", response_model=list[SubstitutionOut], dependencies=[Depends(require_addon("substitutions"))]
    )
    def get_rules(self) -> list[SubstitutionOut]:
        """The user's household's own substitution rules."""
        return [
            SubstitutionOut.model_validate(row, from_attributes=True)
            for row in household_rules(self.session, self.household_id)
        ]

    @router.post(
        "/substitutions",
        response_model=SubstitutionOut,
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(require_addon("substitutions"))],
    )
    def post_rule(self, data: SubstitutionIn) -> SubstitutionOut:
        """Adds an own rule to the user's household."""
        row = add_rule(self.session, self.household_id, data.match, data.replacement, data.allergen)
        return SubstitutionOut.model_validate(row, from_attributes=True)

    @router.delete(
        "/substitutions/{rule_id}",
        response_model=SubstitutionOut,
        dependencies=[Depends(require_addon("substitutions"))],
    )
    def remove_rule(self, rule_id: UUID4) -> SubstitutionOut:
        """Removes an own rule of the user's household; 404 for any other."""
        row = delete_rule(self.session, self.household_id, rule_id)
        if row is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, ErrorResponse.respond("Rule not found"))
        return SubstitutionOut.model_validate(row, from_attributes=True)

    @router.post(
        "/recipes/{slug}/variant",
        response_model=VariantOut,
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(require_addon("substitutions"))],
    )
    def post_variant(self, slug: str, data: VariantIn, request: Request) -> VariantOut:
        """Saves a copy of any recipe of the group with the foods of the chosen allergens replaced; 422 when no
        line can be replaced."""
        recipe = self._recipe(slug)
        hits = self._hits(recipe)
        service = RecipeService(self.repos, self.user, self.household, self.translator)
        try:
            locale = request_locale(self.session, self.user.id, request)
            new = save_variant(service, self.repos, recipe, hits, data.allergens, self._own_rules(), locale)
        except ValueError as e:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, ErrorResponse.respond(str(e))) from e
        return VariantOut(slug=new.slug)
