"""KH: recipes for the Thermomix (D119), whose symbols come along as words. A Rezeptwelt page holds the whole
preparation of a section in one step, a line for each step of the cook, and beside the picture of a symbol its hidden
name in quotes; on a photo the AI reads the signs."""

import re
from typing import Any

from mealie.kh.drafts.caption import step_texts

# goes to the AI with every photo of a recipe; the words were tried with photos of a cookbook
SIGNS = """

If the recipe is for a Thermomix, its steps hold settings such as "5 Min./100 °C/Linkslauf/Stufe 1". Keep the settings
of one go together like that, divided by slashes, and copy every number as printed. Some settings are small signs
instead of words. Write the word for each sign at its place, in the language of the recipe:
- an arrow bent back to the left: Linkslauf (in English: reverse); the same arrow crossed out: Linkslauf aus (reverse
  off)
- a bowl with a lid: Mixtopf (mixing bowl)
- an ear of wheat where the number of a Stufe would stand: Teigstufe (dough mode), as in "3 Min./Teigstufe"; it kneads
  dough
- a spoon where the number of a Stufe would stand: Sanftrührstufe (gentle stir setting), as in
  "20 Min./90 °C/Sanftrührstufe"; it stirs food gently while it cooks, never dough

If the temperature or the time for baking stands beside the steps, such as in a side column, write it into the step that
bakes, too, in a German recipe with °C even where the page has only °: "bei 200 °C 20 Min. backen"."""

# the hidden name of a symbol, with a "Stufe" in front of it that the word already says
_NAME = re.compile(
    r'(?:Stufe\s*(?="\s*(?:Sanftrühr|Modus „Teig)))?'
    r'"\s*(Mixtopf geschlossen|Linkslauf|Sanftrührstufe|Modus „[^“"]+“)\s*"'
)
_WORDS = {"Mixtopf geschlossen": "Mixtopf", "Modus „Teig kneten“": "Teigstufe"}  # the other names are words already


def plain_symbols(text: str) -> str:
    """TEXT with the names of the symbols as the plain words of a Thermomix recipe, which the app shows with a
    symbol."""

    def word(name: re.Match[str]) -> str:
        """The word for a NAME, with a space where its quotes were all that parted it from the text around it."""
        before, after = text[: name.start()][-1:], text[name.end() :][:1]
        return " " * before.isalnum() + _WORDS.get(name[1], name[1]) + " " * (after.isalnum() or after == '"')

    return _NAME.sub(word, text)


def split_steps(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """STEPS (from Mealie's cleaner) divided into their lines, numbered ones read as in a caption; what else a step has,
    such as its section's title, stays on its first line."""
    divided: list[dict[str, Any]] = []
    for step in steps:
        lines = [line.strip() for line in step["text"].splitlines() if line.strip()]
        divided += [({} if n else step) | {"text": text} for n, text in enumerate(step_texts(lines))]
    return divided
