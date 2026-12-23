"""KH: what the book editor sends and keeps (D43, designer D99), in camelCase like every Mealie answer. BookSettings
is also the shape of the JSON in kh_cookbook_print; recipes are named by slug. A book saved before D99 reads with the
defaults below, so it keeps looking as it did."""

from typing import Annotated, Literal

from pydantic import Field, StringConstraints, field_validator

from mealie.schema._mealie import MealieModel

BOOK_TEXT_MAX = 120  # longest title or subtitle

BookText = Annotated[str, StringConstraints(max_length=BOOK_TEXT_MAX)]
PAGE_MM_MIN, PAGE_MM_MAX = 80, 420  # an own page size: from a postcard to A3
CHAPTERS_MAX = 50
PDF_HTML_MAX = 5_000_000  # the pages of a book sent for its PDF; a book of a few hundred recipes stays well below
PRINT_LINKS_MAX = 2000  # recipes whose codes one request asks for, more than a book of PDF_HTML_MAX holds
Layout = Literal["spread", "top", "text"]  # photo left and recipe right, photo above the recipe, text only
Font = Literal["roboto", "lora", "nunito", "kalam"]  # the book's type (D105): shipped in mealie/kh/books/fonts


class BookRecipeSettings(MealieModel):
    """What the book does with one recipe; a recipe without an entry gets these defaults."""

    include: bool = True
    photo: bool = False
    servings: float | None = Field(None, gt=0)  # None: the recipe's own base amount
    layout: Layout | Literal["default"] = "default"  # D99: "default" follows the book's layout


class BookChapter(MealieModel):
    """A chapter of the book (D99): its name, whether it has an own picture (chapter-<id>), its recipes in order."""

    id: Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]{1,40}$")]
    name: Annotated[str, StringConstraints(max_length=80)]
    image: bool = False
    recipes: list[str] = Field(default_factory=list, max_length=1000)


class BookSettings(MealieModel):
    """A cookbook's print settings; None for title or subtitle means the editor's default."""

    title: BookText | None = None
    subtitle: BookText | None = None
    title_page: bool = True
    toc: bool = True
    order: Literal["category", "alpha"] = "category"
    description: bool = True
    notes: bool = True
    oven: bool = True
    recipes: dict[str, BookRecipeSettings] = {}
    # D99, the book designer
    format: Literal["a4", "a5", "square", "custom"] = "a4"
    width_mm: float = Field(170, ge=PAGE_MM_MIN, le=PAGE_MM_MAX)  # the page of "custom"
    height_mm: float = Field(220, ge=PAGE_MM_MIN, le=PAGE_MM_MAX)
    landscape: bool = False
    layout: Layout = "top"  # as books printed before D99
    foreword: Annotated[str, StringConstraints(max_length=2000)] = ""
    cover: Annotated[str, StringConstraints(max_length=200)] | None = None  # "own" picture, a recipe slug, or none
    back_text: Annotated[str, StringConstraints(max_length=600)] = ""
    back_image: bool = False
    chapters: list[BookChapter] | None = Field(None, max_length=CHAPTERS_MAX)  # None: one chapter per first category
    font: Font = "roboto"  # as books printed before D105
    qr: bool = False  # D115: a code beside each recipe that opens it as it is now

    @field_validator("chapters")
    @classmethod
    def _chapter_ids_once(cls, chapters: list[BookChapter] | None) -> list[BookChapter] | None:
        """A chapter id names its picture, so it is there once."""
        if chapters and len({chapter.id for chapter in chapters}) != len(chapters):
            raise ValueError("each chapter id once")
        return chapters


class RecipeFlags(MealieModel):
    """A recipe's marks of ours."""

    own_photo: bool = False


class BookPdf(MealieModel):
    """What the editor sends for the PDF (D100): the whole HTML document of the book's pages with its print CSS."""

    html: str = Field(max_length=PDF_HTML_MAX)


class PrintLinks(MealieModel):
    """The recipes whose QR codes the editor is about to print (D115)."""

    slugs: list[str] = Field(max_length=PRINT_LINKS_MAX)
