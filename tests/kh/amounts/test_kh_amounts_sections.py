"""KH: tests for section headings among ingredient lines ("Für den Boden:", "For the base:"): they become the title of
the next line instead of a line of their own, in German and English."""

import pytest

from mealie.kh.amounts.parse import section_title
from mealie.kh.amounts.service import merge_section_titles
from mealie.schema.recipe.recipe_ingredient import RecipeIngredient

HEADINGS = [
    ("Für den Boden:", "Für den Boden"),
    ("Für die Füllung", "Für die Füllung"),
    ("Für das Dressing", "Für das Dressing"),
    ("Teig:", "Teig"),
    ("Belag:", "Belag"),
    ("For the base:", "For the base"),
    ("For the sauce", "For the sauce"),
    ("Filling:", "Filling"),
]
NOT_HEADINGS = [
    "Boden",  # without a colon or "Für den", a single word may be a food
    "200 g Mehl",
    "Salz",
    "Für 4 Personen:",
    "Für den Teig: 2 EL Öl",
    "Zutaten für 6 Portionen:",
    "Für den Teig nehmen wir bitte sehr viel Mehl",
    "",
    ":",
]


@pytest.mark.parametrize(("line", "title"), HEADINGS)
def test_heading_lines_are_read(line: str, title: str):
    assert section_title(line) == title


@pytest.mark.parametrize("line", NOT_HEADINGS)
def test_ingredient_lines_are_no_headings(line: str):
    assert section_title(line) is None


def lines(*notes: str, **titled: str) -> list[RecipeIngredient]:
    """Text-only lines for NOTES; TITLED maps a note (spaces as underscores) to the title that line already has."""
    return [RecipeIngredient(note=note, title=titled.get(note.replace(" ", "_"))) for note in notes]


def test_a_heading_becomes_the_title_of_the_next_line():
    merged = merge_section_titles(lines("Für den Boden:", "200 g Mehl", "100 g Butter", "Belag:", "3 Eier"))
    assert [(i.note, i.title) for i in merged] == [
        ("200 g Mehl", "Für den Boden"),
        ("100 g Butter", None),
        ("3 Eier", "Belag"),
    ]


def test_english_headings_work_too():
    merged = merge_section_titles(lines("For the base:", "1 cup flour", "Filling:", "2 eggs"))
    assert [i.title for i in merged] == ["For the base", "Filling"]


def test_a_heading_with_nothing_to_title_stays_a_line():
    assert [i.note for i in merge_section_titles(lines("200 g Mehl", "Belag:"))] == ["200 g Mehl", "Belag:"]
    # two headings in a row: the second one titles the line, the first stays
    merged = merge_section_titles(lines("Belag:", "Füllung:", "3 Eier"))
    assert [(i.note, i.title) for i in merged] == [("Belag:", None), ("3 Eier", "Füllung")]
    titled = lines("Belag:", "3 Eier", **{"3_Eier": "Schon ein Titel"})
    assert [i.note for i in merge_section_titles(titled)] == ["Belag:", "3 Eier"]
