"""KH: several recipes from one source (D110). A text with several dishes (each with its own name, ingredients AND
steps) becomes one draft per dish: split by rule at repeated "title, ingredients, steps" blocks, else by the AI's
answer. The drafts share the link and the cover and carry the hint "several_dishes"."""

import shutil

import sqlalchemy as sa
from pydantic import UUID4
from sqlalchemy.orm import Session

from mealie.core.root_logger import get_logger
from mealie.kh.amounts.parse import has_amount
from mealie.kh.drafts.caption import HEADING, MAX_TITLE_CHARS, SERVINGS, STEP_NUMBER, TIMES, caption_lines
from mealie.kh.drafts.files import draft_dir
from mealie.kh.drafts.models import KhDraft
from mealie.kh.drafts.repository import drafts_repo
from mealie.kh.drafts.schemas import DraftOut, DraftSource, DraftStatus, DraftWarning
from mealie.schema.openai._base import OpenAIBase
from mealie.services.openai.openai import OpenAIService

logger = get_logger()

SPLIT_HINT = "several_dishes"
DISHES_PROMPT = """You get the text of a recipe post, a video description or a spoken video. Decide whether it describes
ONE dish or SEVERAL separate dishes. A separate dish has its own name, its own ingredients AND its own preparation.
Parts of one recipe (a dough and its filling, a sauce served with the dish, a topping) are ONE dish, and so are
variations of one dish. For one dish, return an empty list. For several dishes, return each dish in the order of the
text with its name and the part of the text that belongs to it, word for word, without leaving anything of that dish
out. Text that applies to all dishes (an introduction, shared tips) goes into each dish's text."""


class DishPart(OpenAIBase):
    name: str
    text: str


class DishList(OpenAIBase):
    dishes: list[DishPart]


def _heading(line: str) -> str | None:
    """ "ingredients" for a heading that opens a dish's ingredients ("Zutaten:", "Zutaten für 4 Portionen"), "steps"
    for a step heading, None otherwise; "Zutaten für den Teig" opens a section of one recipe, so it is None too."""
    parts = caption_lines(line)
    found = HEADING.match(parts[0]) if parts else None
    if not found:
        return None
    if found["steps"]:
        return "steps"
    qualifier = found["qual"] or ""
    return "ingredients" if not qualifier or any(char.isdigit() for char in qualifier) else None


def _is_info(line: str) -> bool:
    """A servings or time line ("Für 1 Portion", "Backzeit: 25 Minuten"), which may stand between title and heading."""
    return bool(SERVINGS.search(line) or any(pattern.search(line) for pattern, _ in TIMES))


def _is_title(line: str) -> bool:
    """A short line that is no heading, step, ingredient or info: a dish's name."""
    parts = caption_lines(line)
    if len(parts) != 1 or len(parts[0]) > MAX_TITLE_CHARS:
        return False
    text = parts[0]
    return not (HEADING.match(text) or STEP_NUMBER.match(text) or text.startswith("- ") or has_amount(text))


def _title_index(lines: list[str], heading: int, floor: int) -> int | None:
    """The line of the title above the ingredient heading at HEADING, not above FLOOR: blank and info lines are passed
    over, the first other line must look like a title."""
    for index in range(heading - 1, floor - 1, -1):
        line = lines[index].strip()
        if not line or _is_info(line):
            continue
        return index if _is_title(line) else None
    return None


def split_by_rules(text: str) -> list[str]:
    """The dishes' texts when TEXT holds at least two blocks of title, ingredient heading and step heading, each
    starting at its title; [] otherwise. Lines before the first dish's title (an introduction) are left out."""
    lines = text.splitlines()
    kinds = [_heading(line) for line in lines]
    starts: list[int] = []
    for index, kind in enumerate(kinds):
        if kind != "ingredients":
            continue
        if starts and "steps" not in kinds[starts[-1] : index]:
            return []  # two ingredient lists without steps between them: sections of one recipe
        floor = starts[-1] + 1 if starts else 0
        title = _title_index(lines, index, floor)
        if title is None and starts:
            return []  # a second block without a name of its own
        starts.append(title if title is not None else index)
    if len(starts) < 2 or "steps" not in kinds[starts[-1] :]:
        return []
    return ["\n".join(lines[start:end]).strip() for start, end in zip(starts, [*starts[1:], len(lines)], strict=True)]


async def ask_dishes(text: str, service: OpenAIService) -> list[str]:
    """The dishes' texts as the AI finds them in TEXT; [] for one dish, without providers, or when it does not answer.
    A failure is only logged: the recipe is read next and reports the same failure on the draft."""
    if not service.repos.group_ai_providers.get_all():
        return []
    try:
        answer = await service.get_response(DISHES_PROMPT, text, response_schema=DishList)
    except Exception as error:
        logger.info(f"KH: asking the AI for several dishes failed: {type(error).__name__}")
        return []
    if not isinstance(answer, DishList):  # only an answer in the fixed schema counts
        return []
    texts = [dish.text.strip() for dish in answer.dishes if dish.text.strip()]
    return texts if len(texts) > 1 else []


def capped(texts: list[str], limit: int) -> list[str]:
    """TEXTS with at most LIMIT entries; the dishes beyond it stay in the last draft rather than being dropped."""
    return texts if len(texts) <= limit else [*texts[: limit - 1], "\n\n".join(texts[limit - 1 :])]


def is_split(draft: DraftOut) -> bool:
    """Whether the draft is one dish of a source with several (it carries the hint)."""
    return any(warning.kind == SPLIT_HINT for warning in draft.warnings)


def split_draft(session: Session, draft: DraftOut, texts: list[str]) -> tuple[DraftOut, list[UUID4]]:
    """DRAFT keeps the first dish's text; a new working draft with the same link, owner and cover is made for each
    other dish. All carry the hint with the number of dishes, DRAFT next to the hints it has. Returns the updated draft
    and the new drafts' ids."""
    repo = drafts_repo(session, draft.group_id, draft.household_id)
    hint = [DraftWarning(kind=SPLIT_HINT, name=str(len(texts))).model_dump(mode="json", by_alias=True)]
    others: list[UUID4] = []
    for text in texts[1:]:
        other = repo.create(
            {
                "group_id": draft.group_id,
                "household_id": draft.household_id,
                "user_id": draft.user_id,
                "status": DraftStatus.working,
                "source_type": DraftSource.text,
                "source_url": draft.source_url,
                "source_url_normalized": draft.source_url_normalized,
                "source_text": text,
                "original_files": draft.original_files,
                "warnings": hint,
            }
        )
        if draft.original_files:
            shutil.copytree(draft_dir(draft.id), draft_dir(other.id), dirs_exist_ok=True)
        others.append(other.id)
    hints = [warning.model_dump(mode="json", by_alias=True) for warning in draft.warnings] + hint
    session.execute(sa.update(KhDraft).where(KhDraft.id == draft.id).values(source_text=texts[0], warnings=hints))
    session.commit()
    return repo.get_one(draft.id) or draft, others
