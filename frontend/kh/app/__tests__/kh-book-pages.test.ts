// KH: tests for the book designer's page model (D99): the page size of each format, chapters from the categories or
// as the family made them, recipes new in the cookbook, and the spreads the preview shows and the print prints.
import { describe, expect, test } from "vitest";
import { bookRecipes, defaultBookSettings } from "../lib/book";
import { bookSpreads, chapterId, chapterViews, editableChapters, hasBack, layoutOf, pageSize, printPages, recipesToAdd, withRecipeInChapter, type BookPage } from "../lib/book-pages";
import type { KhBookSettings } from "../lib/api/books";

const recipe = (slug: string, name: string, category?: string) =>
  ({ slug, name, recipeCategory: category ? [{ name: category }] : [], recipeServings: 4, image: "x" }) as never;
const settings = (over: Partial<KhBookSettings> = {}): KhBookSettings => ({ ...defaultBookSettings("Lea", "Muster", 2026), ...over });
const RECIPES = [
  recipe("auflauf", "Kartoffel-Auflauf", "Auflauf"),
  recipe("zitrone", "Zitronenkuchen", "Kuchen"),
  recipe("apfel", "Apfelkuchen", "Kuchen"),
  recipe("brot", "Brot"),
];
const OWN = Object.fromEntries(RECIPES.map(r => [(r as { slug: string }).slug, { ownPhoto: true }]));
const kinds = (pages: (BookPage | null)[]) => pages.map(page => (page ? page.kind : "-"));
const views = (over: Partial<KhBookSettings> = {}) => {
  const s = settings(over);
  return chapterViews(RECIPES, bookRecipes(RECIPES, s, OWN), s, "Weitere");
};

describe("page size", () => {
  test("named formats, upright or across, and an own size", () => {
    expect(pageSize(settings({ format: "a5" }))).toEqual({ width: 148, height: 210 });
    expect(pageSize(settings({ format: "a4", landscape: true }))).toEqual({ width: 297, height: 210 });
    expect(pageSize(settings({ format: "square", landscape: true }))).toEqual({ width: 210, height: 210 });
    expect(pageSize(settings({ format: "custom", widthMm: 170, heightMm: 220 }))).toEqual({ width: 170, height: 220 });
    expect(pageSize(settings({ format: "custom", widthMm: 170, heightMm: 220, landscape: true }))).toEqual({ width: 220, height: 170 });
  });
});

describe("chapters", () => {
  test("without own chapters each first category is one, the recipes without one in the last", () => {
    expect(views().map(c => [c.name, c.entries.map(e => e.recipe.name)])).toEqual([
      ["Auflauf", ["Kartoffel-Auflauf"]],
      ["Kuchen", ["Apfelkuchen", "Zitronenkuchen"]],
      ["Weitere", ["Brot"]],
    ]);
  });

  test("the numbers run through the chapters in their order", () => {
    expect(views().flatMap(c => c.entries.map(e => e.number))).toEqual([1, 2, 3, 4]);
  });

  test("own chapters keep their order; a recipe new in the cookbook joins its category's chapter, else the last", () => {
    const chapters = [
      { id: "suess", name: "Kuchen", image: true, recipes: ["zitrone"] },
      { id: "herzhaft", name: "Herzhaftes", image: false, recipes: ["auflauf"] },
    ];
    expect(views({ chapters }).map(c => [c.id, c.entries.map(e => e.recipe.slug)])).toEqual([
      ["suess", ["zitrone", "apfel"]],
      ["herzhaft", ["auflauf", "brot"]],
    ]);
  });

  test("a recipe switched off is not in the book, and a slug no longer in the cookbook is ignored", () => {
    const chapters = [{ id: "a", name: "A", image: false, recipes: ["weg", "auflauf", "zitrone"] }];
    const off = { zitrone: { include: false, photo: false, servings: null } };
    expect(views({ chapters, recipes: off }).flatMap(c => c.entries.map(e => e.recipe.slug))).toEqual(["auflauf", "apfel", "brot"]);
  });

  test("a chapter id comes from its name", () => {
    expect(chapterId("Backen / Kuchen", [])).toBe("backen-kuchen");
    expect(chapterId("Süßes", ["suesses"])).toBe("suesses-2");
    expect(chapterId("!!!", [])).toBe("kapitel");
  });
});

describe("spreads", () => {
  test("cover alone on the right, then foreword and contents, a chapter opener, recipes by layout, the back", () => {
    const over = { foreword: "Hallo", layout: "spread" as const, backText: "Tschüss", recipes: { auflauf: { include: true, photo: true, servings: null } } };
    const pages = bookSpreads(settings(over), views(over).slice(0, 1));
    expect(pages.map(spread => [spread.left?.kind ?? "-", spread.right?.kind ?? "-"])).toEqual([
      ["-", "cover"],
      ["foreword", "toc"],
      ["blank", "chapter"],
      ["photo", "recipe"],
      ["back", "-"],
    ]);
  });

  test("a recipe without an own photo is text only, and two text pages share a spread", () => {
    const s = settings({ titlePage: false, toc: false, layout: "spread" });
    const noPhoto = views({ titlePage: false, toc: false }).slice(1, 2); // Kuchen: two recipes
    noPhoto[0].entries = noPhoto[0].entries.map(entry => ({ ...entry, photo: false }));
    expect(bookSpreads(s, noPhoto).map(spread => [spread.left?.kind ?? "-", spread.right?.kind ?? "-"])).toEqual([
      ["blank", "chapter"],
      ["recipe", "recipe"],
    ]);
  });

  test("one recipe's own layout wins; a page left alone gets a blank partner before the next chapter", () => {
    const s = settings({ titlePage: false, toc: false, layout: "top", recipes: { auflauf: { include: true, photo: true, servings: null, layout: "text" } } });
    const two = views({ titlePage: false, toc: false, recipes: s.recipes }).slice(0, 2);
    const spreads = bookSpreads(s, two);
    expect(spreads.map(spread => [spread.left?.kind ?? "-", spread.right?.kind ?? "-"])).toEqual([
      ["blank", "chapter"],
      ["recipe", "blank"],
      ["blank", "chapter"],
      ["recipe", "recipe"],
    ]);
    expect(spreads[1].left).toMatchObject({ kind: "recipe", photo: false });
  });

  test("ordered A–Z the book has no chapter pages", () => {
    const s = settings({ titlePage: false, toc: false, order: "alpha" });
    const list = chapterViews(RECIPES, bookRecipes(RECIPES, s, OWN), s, "Weitere");
    expect(list).toHaveLength(1);
    expect(kinds(bookSpreads(s, list).flatMap(spread => [spread.left, spread.right]))).not.toContain("chapter");
  });

  test("the print leaves out the missing pages around the cover and the back, but keeps blanks", () => {
    const s = settings({ foreword: "", toc: false, backText: "Ende" });
    const pages = printPages(bookSpreads(s, views({ toc: false }).slice(0, 1)));
    expect(kinds(pages)).toEqual(["cover", "blank", "chapter", "recipe", "blank", "back"]);
  });

  test("a single recipe card is one page", () => {
    const s = settings({ titlePage: false, toc: false, order: "alpha" });
    const one = chapterViews([RECIPES[0]], bookRecipes([RECIPES[0]], s, OWN), s, "Weitere");
    expect(kinds(printPages(bookSpreads(s, one)))).toEqual(["recipe"]);
  });
});

describe("adding a recipe", () => {
  const all = [{ slug: "b", name: "Bananenbrot" }, { slug: "a", name: "Apfelkuchen" }, { slug: "k", name: "Kürbissuppe" }];

  test("offers the recipes not in the book, A–Z, filtered by title", () => {
    expect(recipesToAdd(all, ["k"], "").map(r => r.slug)).toEqual(["a", "b"]);
    expect(recipesToAdd(all, [], "KUCH").map(r => r.slug)).toEqual(["a"]);
    expect(recipesToAdd(all, [], "xyz")).toEqual([]);
  });

  test("an added recipe goes to the end of the chosen chapter, and the chapters become own ones", () => {
    const next = withRecipeInChapter(settings(), RECIPES, "brot", "kuchen", "Weitere");
    expect(next.chapters?.find(c => c.id === "kuchen")?.recipes).toEqual(["apfel", "zitrone", "brot"]);
    expect(next.chapters?.flatMap(c => c.recipes).filter(slug => slug === "brot")).toHaveLength(1);
  });

  test("editable chapters: the stored ones plus each recipe once", () => {
    const chapters = [{ id: "a", name: "A", image: false, recipes: ["brot", "brot"] }];
    const list = editableChapters(RECIPES, settings({ chapters }), "Weitere");
    expect(list.flatMap(c => c.recipes).sort()).toEqual(["apfel", "auflauf", "brot", "zitrone"]);
  });
});

describe("small rules", () => {
  const entry = (photo: boolean) => ({ number: 1, recipe: RECIPES[0], photo, servings: 4 }) as never;

  test("a recipe's own layout wins, photo left without a photo is text only", () => {
    const s = settings({ layout: "spread", recipes: { auflauf: { include: true, photo: true, servings: null, layout: "top" } } });
    expect(layoutOf(s, entry(true))).toBe("top");
    expect(layoutOf(settings({ layout: "spread" }), entry(true))).toBe("spread");
    expect(layoutOf(settings({ layout: "spread" }), entry(false))).toBe("text");
  });

  test("the back page needs a text or a picture", () => {
    expect(hasBack(settings())).toBe(false);
    expect(hasBack(settings({ backText: "  " }))).toBe(false);
    expect(hasBack(settings({ backText: "Ende" }))).toBe(true);
    expect(hasBack(settings({ backImage: true }))).toBe(true);
  });
});
