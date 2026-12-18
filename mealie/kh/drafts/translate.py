"""KH: translates the recipe data of a page written in another language than the recipe language (D113), with Mealie's
own translate step: one AI request per page. A page that does not name its language stays as it is."""

import re

from mealie.core.root_logger import get_logger
from mealie.kh.i18n.locale import recipe_language
from mealie.schema.recipe.recipe import RecipeDraft
from mealie.services.openai.openai import OpenAIService
from mealie.services.recipe.ai_recipe_service import AIRecipeService
from mealie.services.recipe.import_workflow.context import WorkflowContext, WorkflowInput, WorkflowOptions
from mealie.services.recipe.import_workflow.steps.translate_recipe import TranslateRecipeStep, language_code

logger = get_logger()

# the lang attribute of the page's <html> tag, e.g. <html lang="en-GB">
HTML_LANG = re.compile(r"<html\b[^>]*?\blang\s*=\s*[\"']?([a-z]{2,3}(?:[-_][a-z0-9]+)*)", re.IGNORECASE)


def page_language(html: str) -> str | None:
    """The language a page names in its <html> tag ("en-GB"), or None when it names none."""
    match = HTML_LANG.search(html)
    return match[1] if match else None


def needs_translation(page: str | None, target: str | None) -> bool:
    """Whether a page in language PAGE is translated into the recipe language TARGET: only when both are known and
    differ, so a page in the recipe language or one that does not say its language never costs an AI request."""
    page_code, target_code = language_code(page), language_code(target)
    return bool(page_code and target_code and page_code != target_code)


async def in_recipe_language(recipe: RecipeDraft, html: str, ai: AIRecipeService) -> RecipeDraft | None:
    """The page's RECIPE translated into the recipe language when its HTML names another one; None when it stays."""
    language = recipe_language()
    if not (language and needs_translation(page_language(html), language)):
        return None
    return await translate_recipe(recipe, language, ai)


async def translate_recipe(recipe: RecipeDraft, language: str, ai: AIRecipeService) -> RecipeDraft | None:
    """RECIPE in LANGUAGE, or None when the AI is not set up or gives no answer: the untranslated recipe is worth more
    than none, as with Mealie's own optional step. The step rebuilds the recipe from the translated texts, so the
    page's picture and address are carried over."""
    ctx = WorkflowContext(
        input=WorkflowInput(url=recipe.org_url),
        options=WorkflowOptions(translate_language=language),
        repos=ai.repos,
        translator=ai.translator,
        ai=OpenAIService(ai.repos),
        user=ai.user,
        household=ai.household,
        draft_recipe=recipe,
    )
    try:
        await TranslateRecipeStep().run(ctx)
    except Exception as error:  # no AI, no quota, a timeout: the page's own recipe stays
        logger.info(f"KH: the recipe from {recipe.org_url} stays untranslated: {error}")
        return None
    translated = ctx.draft_recipe
    if translated is None or translated is recipe:  # the step keeps the original when the answer came back empty
        return None
    return translated.model_copy(update={"image": recipe.image, "org_url": recipe.org_url})
