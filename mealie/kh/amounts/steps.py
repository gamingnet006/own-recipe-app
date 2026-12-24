"""KH: amounts in the step text (D39, A2, D19): where a step names an ingredient's amount or a part of it
("125 g Mehl" for 250 g Mehl), the place is linked to that ingredient so the view can scale it; the text itself stays
as written. After an edit a link follows its text or goes."""

import re
from collections.abc import Sequence
from itertools import dropwhile
from uuid import UUID

from mealie.kh.amounts.line import key, unit_words
from mealie.kh.amounts.parse import PURPOSE_LINE, QUANTITY, WORD, amount_of, stem, unit_at
from mealie.kh.amounts.schemas import DraftStepAmount, LineAmountOut, StepAmountOut, StepShareOut
from mealie.schema.recipe.recipe import RecipeDraft, RecipeOut
from mealie.schema.recipe.recipe_ingredient import IngredientUnitCreate, IngredientUnitOut, RecipeIngredient
from mealie.schema.recipe.recipe_step import IngredientReferences, RecipeStep
from mealie.services.parser_services.parser_utils.unit_utils import UnitConverter

PARTS = (1, 1 / 2, 1 / 3, 1 / 4, 2 / 3, 3 / 4)  # what a step may take of an ingredient
PART_WORDS = ("gelb", "weiß", "dotter", "klar")  # a step names the part of an egg it uses: "2 Eigelbe"
LETTERS = re.compile(r"[^\W\d_]+")  # the words of a text, without numbers and punctuation
# a first step that only says what the recipe makes, as pages read without AI carry it: "Für 12 Muffins."
YIELD_STEP = re.compile(r"^\s*(?:für|ergibt)\s+(?:ca\.\s*)?(\d+)\s+([^\W\d_][\w-]*)\s*[.:]?\s*$", re.IGNORECASE)
# shortest name that counts as part of a compound ("Lachs" in "Lachsfilets"); shorter ones ("Ei") would match inside
# too many other words
MIN_COMPOUND_PART = 4
TOLERANCE = 0.02  # how far, relative, a step's amount may be from such a part (83 g of 250 g is ⅓)
# a step that uses every ingredient not used yet, or all of them: "die restlichen Zutaten", "alle Zutaten verrühren"
REST_STEP = re.compile(
    r"\b(?:restlich|übrig)\w*\s+zutaten\b|\b(?:remaining|other|rest of the)\s+ingredients\b", re.IGNORECASE
)
ALL_STEP = re.compile(
    r"\balle\s+zutaten\b|\ball\s+(?:the\s+)?ingredients\b"
    r"|\balles\s+(?:gut\s+)?(?:zusammen\s*)?(?:ver)?(?:rühr|misch|meng|knet|mix)|\bmix\s+everything\b",
    re.IGNORECASE,
)
LEFT = -1.0  # the share a step names with "die restliche Milch": what earlier steps left of the line
# words that say a step takes only a part of a line, before its name ("die Hälfte der Milch", "etwas Mehl"), by stem:
# the share they name, None for a part of unknown size, LEFT for what is left
PART_SHARES: dict[str, float | None] = {
    stem(word): share
    for word, share in (
        *((word, 1 / 2) for word in ("Hälfte", "halb", "half")),
        *((word, 1 / 3) for word in ("Drittel", "third")),
        *((word, 1 / 4) for word in ("Viertel", "quarter")),
        *((word, None) for word in ("Teil", "etwas", "some", "part")),
        *((word, LEFT) for word in ("restlich", "übrig", "Rest", "remaining", "rest")),
    )
}
# "Alle Zutaten für die Soße": the word after "für" names a section of the lines by its title
SECTION_WORD = re.compile(r"\b(?:für|for)\s+(?:(?:den|die|das|the)\s+)?([^\W\d_]+)", re.IGNORECASE)
COUNTS = {stem(word): count for word, count in (("zwei", 2), ("drei", 3), ("two", 2), ("three", 3))}  # "zwei Drittel"
PART_WINDOW = 3  # how many words before the name a part word may stand
_WORD = r"[^\W\d_]+(?:[^\w\s]+[^\W\d_]+)*"  # hyphens and the like in it included: "Bio-Zitronen"
NEXT_WORDS = re.compile(rf"\s*{_WORD}(?:\s+{_WORD})?")  # up to two words right after a number: "große Eier"


def readable(text: str) -> str:
    """The text in the same length, written so QUANTITY reads it: plain spaces and decimal points."""
    text = "".join(" " if char.isspace() else char for char in text)
    return re.sub(r"(?<=\d),(?=\d)", ".", text)


def name_stems(ingredient: RecipeIngredient, units: dict[str, IngredientUnitOut] | None = None) -> set[str]:
    """The stems a step names the ingredient by: its food, else the first word of its note after a unit left there
    ("ml Milch" names Milch; UNITS are the group's) and after lowercase words and unit words the group lacks before
    the name ("g Mehl", "frische Petersilie", "Würfel Hefe"), and that word joined with a part of it ("Eigelb" for
    "Ei"); empty without a name."""
    text = ingredient.food.name if ingredient.food else ingredient.note or ""
    found = unit_at(text, units) if units and not ingredient.food else None
    words = LETTERS.findall(text[found[1] :] if found else text)
    if not ingredient.food:  # German nouns start with a capital: a unit the group lacks or an adjective comes first
        words = list(dropwhile(lambda word: word.islower() or key(word) in unit_words(), words)) or words
    if not words:
        return set()
    base = stem(words[0])
    return {base, *(stem(base + part) for part in PART_WORDS)}


def part_of(value: float, quantity: float | None) -> float | None:
    """Which of PARTS VALUE is of QUANTITY, within TOLERANCE; None for any other share."""
    if not quantity:
        return None
    share = value / quantity
    return next((part for part in PARTS if abs(share - part) <= TOLERANCE * part), None)


def unit_factor(unit: IngredientUnitCreate | None, to: IngredientUnitCreate | None) -> float | None:
    """How many of TO one UNIT is: 1 for the same unit or none on both sides, else by Mealie's standard units for
    units of one kind ("500 ml" of "1 l", "250 g" of "1 kg"); None when they do not convert."""
    if getattr(unit, "id", None) == getattr(to, "id", None):
        return 1
    if not (
        unit and to and unit.standard_quantity and unit.standard_unit and to.standard_quantity and to.standard_unit
    ):
        return None
    converter = UnitConverter()
    if not converter.can_convert(unit.standard_unit, to.standard_unit):
        return None
    value, _ = converter.convert(unit.standard_quantity, unit.standard_unit, to.standard_unit)
    return value / to.standard_quantity


def compound_part(part: str, word: str) -> bool:
    """Whether PART is WORD or begins or ends it as a compound part ("lachs" in "lachsfilets", "spinat" in
    "rahmspinat"); parts shorter than MIN_COMPOUND_PART only count whole."""
    return part == word or (len(part) >= MIN_COMPOUND_PART and (word.startswith(part) or word.endswith(part)))


def names_by_compound(names: set[str], word: str) -> bool:
    """Whether WORD and one of NAMES are compound parts of each other ("Lachs" and "Lachsfilets"); all are stems."""
    return any(compound_part(name, word) or compound_part(word, name) for name in names)


Named = list[tuple[RecipeIngredient, set[str]]]  # the lines of a recipe with their name_stems


def lines_named(word: str, named: Named) -> list[RecipeIngredient]:
    """The lines of NAMED a step's WORD names: those it names by its stem, else, for a capitalized word, those it
    names as a compound part either way ("Lachs" and "Lachsfilets"). So "Buttermilch" names the Buttermilch line and
    not the Butter line beside it, and a verb ("schlagen", "backen") no "Schlagsahne" or "Backpulver"."""
    base = stem(word)
    exact = [line for line, names in named if base in names]
    if exact or not word[:1].isupper():
        return exact
    return [line for line, names in named if names_by_compound(names, base)]


def link_quantities(recipe: RecipeDraft | RecipeOut, units: dict[str, IngredientUnitOut]) -> list[DraftStepAmount]:
    """Every place in the steps that names an ingredient's amount or a part of it: number, then the ingredient's
    unit (or none for both), then a word with the stem of the ingredient's name. A range in a step stays free."""
    links: list[DraftStepAmount] = []
    named = [(line, name_stems(line, units)) for line in recipe.recipe_ingredient]
    for place, step in enumerate(recipe.recipe_instructions or []):
        text = readable(step.text)
        for match in QUANTITY.finditer(text):
            value, upper = amount_of(match)
            after = text[match.end() :]
            found = unit_at(after, units)
            unit, end = found if found else (None, 0)
            words = WORD.findall(after[end:])
            if upper is not None or not words:
                continue
            for ingredient in lines_named(words[0], named):
                factor = unit_factor(unit, ingredient.unit)
                part = part_of(value * factor, ingredient.quantity) if factor else None
                if part:
                    start, stop = match.start(), match.end() + end
                    links.append(
                        DraftStepAmount(
                            step=place,
                            start=start,
                            end=stop,
                            text=step.text[start:stop],
                            reference_id=ingredient.reference_id,
                            fraction=part,
                        )
                    )
                    break
    return links


def line_amount(note: str, quantity: float | None, units: dict[str, IngredientUnitOut]) -> LineAmountOut | None:
    """Where the amount of a text-only line stands in its text and what it is ("1 l" in "1 l Milch"), so a view can
    show a step's share of it in the line's own words; None unless it is the single amount QUANTITY the line was read
    with."""
    text = readable(note)
    match = QUANTITY.search(text)
    if match is None:
        return None
    value, upper = amount_of(match)
    if upper is not None or value != quantity:
        return None
    found = unit_at(text[match.end() :], units)
    unit, end = found if found else (None, 0)
    stop = match.end() + end
    return LineAmountOut(start=match.start(), end=stop, text=note[match.start() : stop], quantity=value, unit=unit)


def recheck_link(text: str, link: StepAmountOut, line: RecipeIngredient) -> StepAmountOut | None:
    """The link for the step's text as it is now: at the place of its text nearest the old one (the old place where
    it still stands), and None when the text is gone. Never inside another number ("1250 g") or a range, and a number
    without a unit only where its LINE is named right after it, so "2 Eier" does not become "2 Minuten"."""
    places = [
        match.start()
        for match in QUANTITY.finditer(readable(text))
        if readable(link.text).startswith(match.group()) and text.startswith(link.text, match.start())
    ]
    if not LETTERS.search(link.text):
        named = [(line, name_stems(line))]
        after = {place: NEXT_WORDS.match(text, place + len(link.text)) for place in places}
        places = [
            place for place, words in after.items() if words and any(lines_named(w, named) for w in words[0].split())
        ]
    if not places:
        return None
    start = min(places, key=lambda place: abs(place - link.start))
    return link.model_copy(update={"start": start, "end": start + len(link.text)})


def link_steps(recipe: RecipeDraft | RecipeOut, units: dict[str, IngredientUnitOut]) -> None:
    """Links each step to the ingredients its text names, for recipes whose steps came without links (pages read
    without AI). Steps that are linked already, by the AI or a person, leave the whole recipe as it is."""
    if not any(step.ingredient_references for step in recipe.recipe_instructions or []):
        link_named_lines(recipe, units)


def link_named_lines(recipe: RecipeDraft | RecipeOut, units: dict[str, IngredientUnitOut]) -> None:
    """Links each step without links to the ingredients its text names; a step with links keeps them. On read this
    gives edited and hand-written recipes their steps' ingredients (D104)."""
    named = [(line, name_stems(line, units)) for line in recipe.recipe_ingredient]
    for step in recipe.recipe_instructions or []:
        if step.ingredient_references:
            continue
        used = [line for word in LETTERS.findall(step.text) for line in lines_named(word, named)]
        step.ingredient_references = [
            IngredientReferences(reference_id=ref) for ref in dict.fromkeys(line.reference_id for line in used) if ref
        ]


def part_before(words: list[str], index: int) -> float | None:
    """The share a part word up to PART_WINDOW words before WORDS[INDEX] names, with a count before it ("zwei
    Drittel"); None for a part of unknown size, LEFT for what is left, 1 without a part word. WORDS are stems."""
    for at in range(index - 1, max(index - PART_WINDOW, 0) - 1, -1):
        if words[at] in PART_SHARES:
            share = PART_SHARES[words[at]]
            return share * COUNTS.get(words[at - 1], 1) if share and share > 0 and at else share
    return 1


def share_in_step(
    step: RecipeStep,
    place: int,
    line: RecipeIngredient,
    links: Sequence[StepAmountOut],
    units: dict[str, IngredientUnitOut],
) -> float | None:
    """How much of LINE STEP (at PLACE) takes: the fraction of an amount linked to it ("125 ml" of 250 ml Milch), else
    the share of a part word shortly before its name ("die Hälfte der Milch"); None for a part of unknown size ("etwas
    Mehl"), LEFT for what earlier steps left ("die restliche Milch"), 1 for the whole line."""
    linked = (link.fraction for link in links if link.step == place and link.reference_id == line.reference_id)
    if (fraction := next(linked, None)) is not None:
        return fraction
    raw = LETTERS.findall(step.text)
    words = [stem(word) for word in raw]
    names = name_stems(line, units)
    # its name, else a compound of it, so "die Hälfte der Buttermilch und die Butter" takes all of the butter
    places = [at for at, word in enumerate(words) if word in names]
    places = places or [at for at, word in enumerate(raw) if lines_named(word, [(line, names)])]
    return part_before(words, places[0]) if places else 1


def left_of(taken: dict[UUID | None, float | None], line: UUID | None) -> float | None:
    """What the steps so far left of LINE, by the shares TAKEN of it; None when one of them was of unknown size."""
    share = taken.get(line, 0.0)
    return None if share is None else 1 - share


def for_purpose(line: RecipeIngredient) -> bool:
    """Whether LINE says what it is for (PURPOSE_LINE) in its food's name, note or original text."""
    texts = (line.food.name if line.food else "", line.note or "", line.original_text or "")
    return any(PURPOSE_LINE.search(text) for text in texts)


def section_lines(text: str, lines: Sequence[RecipeIngredient], refs: list[UUID | None]) -> list[UUID | None]:
    """REFS in the section the step TEXT names after "für" or "for" by a word of its title ("Alle Zutaten für die
    Soße", a section titled "Für die Soße"); all REFS when it names none. A line's title starts its section."""
    found = SECTION_WORD.search(text)
    if not found:
        return refs
    word, title = stem(found.group(1)), ""
    inside = set()
    for line in lines:
        title = line.title or title
        if word in {stem(part) for part in LETTERS.findall(title)}:
            inside.add(line.reference_id)
    return [ref for ref in refs if ref in inside] or refs


def link_all_steps(
    recipe: RecipeDraft | RecipeOut, links: Sequence[StepAmountOut], units: dict[str, IngredientUnitOut]
) -> list[StepShareOut]:
    """Links a step that says it uses all ingredients to every line, and one that names the remaining ones to the
    lines earlier steps left something of (or a part of unknown size), both without lines for a purpose ("Öl zum
    Anbraten") and within the section the step names ("für die Soße"); a step keeps the links it has. Returns the
    share of a line a step takes where it is not the whole line: its part ("die Hälfte der Milch"), or in a step for
    the remaining ones what earlier steps left of it, when all their shares are known. Runs after the links by name
    and the AI's, and on a copy of a saved recipe for its shares."""
    lines: dict[UUID | None, RecipeIngredient] = {line.reference_id: line for line in recipe.recipe_ingredient}
    taken: dict[UUID | None, float | None] = {}  # the share of each line the steps so far take
    shares: list[StepShareOut] = []
    usable = [ref for ref, line in lines.items() if not for_purpose(line)]
    for place, step in enumerate(recipe.recipe_instructions or []):
        rest = REST_STEP.search(step.text)
        own = [ref.reference_id for ref in step.ingredient_references]
        if rest:
            scope = section_lines(step.text, recipe.recipe_ingredient, usable)
            own += [line for line in scope if (left := left_of(taken, line)) is None or left > TOLERANCE]
        elif ALL_STEP.search(step.text):
            own += section_lines(step.text, recipe.recipe_ingredient, usable)
        refs = list(dict.fromkeys(own))
        if len(refs) > len(step.ingredient_references):
            step.ingredient_references = [IngredientReferences(reference_id=ref) for ref in refs]
        for ref in refs:
            share = share_in_step(step, place, lines[ref], links, units) if ref in lines else 1
            left = left_of(taken, ref)
            if share == LEFT or (rest and share == 1):  # "die restliche Milch", or a line in "die restlichen Zutaten"
                share = left if left is not None and left > TOLERANCE else 1
            if ref is not None and share is not None and share < 1:
                shares.append(StepShareOut(step=place, reference_id=ref, fraction=share))
            taken[ref] = None if share is None or left is None else 1 - left + share
    return shares


def yield_from_steps(recipe: RecipeDraft | RecipeOut) -> None:
    """Turns a first step that only names the yield ("Für 12 Muffins.") into servings and yield, when the recipe has
    no servings of its own (none or 1); otherwise the steps stay as they are."""
    steps = recipe.recipe_instructions or []
    found = YIELD_STEP.match(steps[0].text) if steps else None
    if found is None or (recipe.recipe_servings or 0) > 1:
        return
    count = float(found.group(1))
    recipe.recipe_servings, recipe.recipe_yield_quantity, recipe.recipe_yield = count, count, found.group(2)
    recipe.recipe_instructions = steps[1:]
