"""KH: reads a structured description (shared text, video or Pinterest caption) without AI: headings, ingredient lines
with amounts, numbered steps, German and English. Returns None unless the result is usable, so the AI reads the rest;
read_clean_caption() is the strict reading that comes before the AI (D106), parse_caption() the fallback without one."""

import re
import unicodedata
from typing import Any

from mealie.kh.amounts.parse import LIST_MARK, SECTION_START, has_amount, section_title
from mealie.schema.recipe.recipe import RecipeDraft
from mealie.schema.recipe.recipe_ingredient import RecipeIngredient
from mealie.schema.recipe.recipe_step import RecipeStep

MIN_INGREDIENTS = 2  # fewer ingredient lines are no recipe
MIN_STEPS = 1
MAX_TITLE_CHARS = 100  # a longer first line is a sentence, not a title
MAX_INFO_WORDS = 6  # a servings or time line ("Backzeit: 25 Minuten") is short
MAX_PLAIN_INGREDIENT_WORDS = 6  # without amount an ingredient is short ("Salz und Pfeffer nach Geschmack")
MAX_STEP_WORDS = 60  # a longer step is prose the AI splits into steps better

INLINE_BULLETS = re.compile(r"[•·▪◦‣]")  # captions often put a whole list on one line, split by bullets
LINKS_AND_TAGS = re.compile(r"(?:https?://|www\.)\S+|(?<!\S)[#@]\w+", re.IGNORECASE)
KEYCAP = re.compile(r"(\d)\ufe0f?\u20e3")  # "1️⃣" is a step number
BULLET_START = re.compile(r"^[-–*]\s+")
ING_WORDS = (
    r"zutaten|ihr braucht|du brauchst|das brauchst du|ihr benötigt|du benötigst|einkaufsliste|ingredients"
    r"|you(?:'|’)?ll need|you need|what you need"
)
STEP_WORDS = (
    r"zubereitung|anleitung|(?:und )?so geht(?:'|’)?s|(?:und )?so gehts|schritte|instructions|method|directions"
    r"|steps|how to make it|how to"
)
# Headings that tell the caption's language, named like KH_RECIPE_LANGUAGE ("German", "English")
LANGUAGE_HEADINGS = {
    "German": re.compile(r"\b(?:zutaten|ihr braucht|du brauchst|zubereitung|anleitung|so geht)", re.IGNORECASE),
    "English": re.compile(
        r"\b(?:ingredients|you(?:'|’)?ll need|you need|instructions|method|directions)\b", re.IGNORECASE
    ),
}
HEADING = re.compile(
    rf"^(?:(?P<ing>{ING_WORDS})(?:\s+(?:für|for)\s+(?P<qual>.+?))?|(?P<steps>{STEP_WORDS}))\s*:?$", re.IGNORECASE
)
INLINE_HEADING = re.compile(rf"\s*\b({ING_WORDS}|{STEP_WORDS})\s*:\s*", re.IGNORECASE)  # "... Eier Zubereitung: 1. ..."
STEP_NUMBER = re.compile(  # also "1.) Mehl" and, without a space, "1.Mehl"
    r"^(?:(?:schritt|step)\s+)?\d{1,2}\s*(?:[.):]+(?:\s+|(?=[^\W\d]))|[–-]\s+(?!\d))", re.IGNORECASE
)
INLINE_STEP = re.compile(r"\s+(?=\d{1,2}[.)]\s+[^\W\d])")  # "1. Mischen 2. Backen" on one line

# "1 Portion" and "1 Person" are singular: "portionen?" alone missed them
SERVINGS = re.compile(
    r"\b(\d{1,3})\s*(?:portion(?:en)?|person(?:en)?|servings?|people)\b|\b(?:serves|portionen|servings)\s*:?\s*(\d{1,3})\b",
    re.IGNORECASE,
)
TIME_VALUE = r"(\d+(?:[.,]\d+)?\s*(?:minuten|minutes|minute|min|stunden|stunde|std|hours|hour|hrs|hr|h)\b\.?)"
TIMES = tuple(
    (re.compile(rf"\b(?:{words})\s*:?\s*{TIME_VALUE}", re.IGNORECASE), field)
    for words, field in (
        (r"zubereitungszeit|arbeitszeit|vorbereitungszeit|prep(?:aration)? time", "prep_time"),
        (r"backzeit|kochzeit|garzeit|cook(?:ing)? time|bake time", "perform_time"),
        (r"gesamtzeit|total time", "total_time"),
    )
)


def _is_noise(char: str) -> bool:
    """Emojis and pictographs, and the invisible characters that join or decorate them."""
    return char in "️‍⃣" or (unicodedata.category(char) in ("So", "Sk") and ord(char) > 0x2000)


def caption_lines(text: str) -> list[str]:
    """TEXT as clean lines: no links, hashtags, mentions or emojis; bullets as "- " lines; headings and numbered steps
    that sit inline in a one-line caption on lines of their own."""
    text = INLINE_BULLETS.sub("\n- ", LINKS_AND_TAGS.sub(" ", text))
    text = "".join(char for char in KEYCAP.sub(r"\1. ", text) if not _is_noise(char))
    lines: list[str] = []
    for raw in text.splitlines():
        line = INLINE_HEADING.sub(r"\n\1:\n", BULLET_START.sub("- ", " ".join(raw.split())))
        for part in (part.strip() for part in line.split("\n")):
            if part and STEP_NUMBER.match(part):
                lines.extend(INLINE_STEP.split(part))
            elif part:
                lines.append(part)
    return lines


def _info(lines: list[str]) -> dict[str, str | float]:
    """Servings and times found in the lines ("für 4 Portionen", "Backzeit 25 Minuten"); the first of each counts."""
    found: dict[str, str | float] = {}
    text = "\n".join(lines)
    if match := SERVINGS.search(text):
        found["recipe_servings"] = float(match.group(1) or match.group(2))
    for pattern, field in TIMES:
        if match := pattern.search(text):
            found[field] = match.group(1)
    return found


def _is_info(line: str) -> bool:
    """Whether LINE only names servings or a time; it is no ingredient, step or title then."""
    short = len(line.split()) <= MAX_INFO_WORDS and not has_amount(line) and not HEADING.match(line)
    return short and bool(SERVINGS.search(line) or any(pattern.search(line) for pattern, _ in TIMES))


def _ingredient_like(line: str) -> bool:
    """A bullet line or a line starting with an amount."""
    return line.startswith("- ") or has_amount(line)


def _split(lines: list[str]) -> tuple[list[str], list[str], list[str], bool]:
    """The lines before any heading, the ingredient part, the step part, and whether an ingredient heading was seen.
    A numbered line starts the steps; "Für den Teig:" starts the ingredients; "Zutaten für die Soße:" is both a
    heading and the title of an ingredient section."""
    head: list[str] = []
    ingredients: list[str] = []
    steps: list[str] = []
    bucket, headed = head, False
    for line in lines:
        found = HEADING.match(line)
        if found and found["steps"]:
            bucket = steps
        elif found:
            bucket, headed = ingredients, True
            if found["qual"] and not any(char.isdigit() for char in found["qual"]):
                ingredients.append(line.rstrip(": ") + ":")  # section title: "Zutaten für die Soße"
        elif STEP_NUMBER.match(line):
            bucket = steps
            steps.append(line)
        elif bucket is not steps and line.endswith(":") and SECTION_START.match(line):
            bucket, headed = ingredients, True
            ingredients.append(line)
        else:
            bucket.append(line)
    return head, ingredients, steps, headed


def _ingredients(lines: list[str]) -> list[RecipeIngredient]:
    """Ingredient lines as text (the amount reading comes later); a heading line starts the next one's section."""
    result: list[RecipeIngredient] = []
    title: str | None = None
    for line in lines:
        body = LIST_MARK.sub("", line)
        if (heading := section_title(body)) and not _ingredient_like(line):
            title = heading
        elif body:
            result.append(RecipeIngredient(note=body, title=title))
            title = None
    return result


def step_texts(lines: list[str]) -> list[str]:
    """Numbered lines are the steps and the lines after one continue it; without numbers every line is a step."""
    numbered = any(STEP_NUMBER.match(line) for line in lines)
    texts: list[str] = []
    for line in lines:
        match = STEP_NUMBER.match(line)
        body = LIST_MARK.sub("", line[match.end() :] if match else line)
        if match or not (numbered and texts):
            texts.append(body)
        else:
            texts[-1] += f" {body}"
    return [text for text in texts if text]


def _title(head: list[str]) -> str | None:
    """The first line that is no ingredient, without decoration ("| Crêpes |" → "Crêpes")."""
    for line in head:
        if not _ingredient_like(line):
            title = re.sub(r"^[\W_]+|[\W_]+$", "", line)
            return title if title and len(title) <= MAX_TITLE_CHARS else None
    return None


def _headless_ingredients(head: list[str]) -> list[str]:
    """Without an ingredient heading: the ingredient-like lines (and section titles between them) of the first to the
    last one, if there are enough."""
    like = [index for index, line in enumerate(head) if _ingredient_like(line)]
    if len(like) < MIN_INGREDIENTS:
        return []
    return [
        line
        for line in head[like[0] : like[-1] + 1]
        if _ingredient_like(line) or section_title(LIST_MARK.sub("", line))
    ]


def _read(text: str) -> tuple[RecipeDraft | None, bool]:
    """The recipe in TEXT if it is structured enough (a title, at least MIN_INGREDIENTS ingredient lines and MIN_STEPS
    steps), and whether it is clean (D106): an ingredient heading, nothing with an amount before it, every ingredient
    line an amount, a section title or short, no step of prose. The intro after the title becomes the description."""
    lines = caption_lines(text)
    info = _info(lines)
    head, ingredient_part, step_part, headed = _split([line for line in lines if not _is_info(line)])
    ingredients = _ingredients(ingredient_part if headed else _headless_ingredients(head))
    steps = [RecipeStep(title="", text=text) for text in step_texts(step_part)]
    title = _title(head)
    if not title or len(ingredients) < MIN_INGREDIENTS or len(steps) < MIN_STEPS:
        return None, False
    clean = (
        headed
        and not any(_ingredient_like(line) for line in head)
        and all(
            has_amount(line) or section_title(line) or len(line.split()) <= MAX_PLAIN_INGREDIENT_WORDS
            for line in (LIST_MARK.sub("", line) for line in ingredient_part)
        )
        and all(len(step.text.split()) <= MAX_STEP_WORDS for step in steps)
    )
    found: dict[str, Any] = {"name": title, "recipe_ingredient": ingredients, "recipe_instructions": steps, **info}
    if clean and head[1:]:  # clean: the head is the title and an intro, nothing of the recipe
        found["description"] = " ".join(head[1:])
    return RecipeDraft.model_validate(found), clean


def parse_caption(text: str) -> RecipeDraft | None:
    """The recipe in TEXT if it is structured enough, else None and the AI reads it. The language of the headings does
    not matter, German and English both work; the recipe stays in the language it was written in."""
    return _read(text)[0]


def read_clean_caption(text: str) -> RecipeDraft | None:
    """The recipe in TEXT only if it is clean enough to need no AI at all (D106), else None."""
    recipe, clean = _read(text)
    return recipe if clean else None


def caption_language(text: str) -> str | None:
    """The language of TEXT's headings as an English name ("German", "English"), or None when they don't tell (no
    headings, or both languages)."""
    found = [name for name, words in LANGUAGE_HEADINGS.items() if words.search(text)]
    return found[0] if len(found) == 1 else None
