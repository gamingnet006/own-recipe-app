// KH: the book designer's page model (D99): the page size of a format, the chapters (from the first categories or as
// the family made them) and the spreads, which the preview shows side by side and the print prints one after the
// other. No Vue, no requests.
import type { KhBookChapter, KhBookLayout, KhBookSettings } from "./api/books";
import { byCategoryThenTitle, recipeSettings, type BookEntry } from "./book";
import type { RecipeOut } from "~/lib/api/types/recipe";

/** Width and height in millimetres of the named formats, upright. */
export const FORMATS = { a4: [210, 297], a5: [148, 210], square: [210, 210] } as const;
const ID_MAX = 40;
const PAGE_MARGIN_MM = 12;
const PRINT_SHOP_BLEED_MM = 3; // what print shops ask for around the trim size

/** The page in millimetres: the format, its own size for "custom", turned across when LANDSCAPE. */
export function pageSize(settings: KhBookSettings): { width: number; height: number } {
  let [width, height] = settings.format === "custom" ? [settings.widthMm, settings.heightMm] : FORMATS[settings.format];
  if (settings.landscape !== (width > height) && width !== height) [width, height] = [height, width];
  return { width, height };
}

/** The @page rule of the book: its page size and margin, for the print dialog and the server's PDF. For a PRINT_SHOP
 * the size stays the trim size and WeasyPrint adds the bleed around it, with crop marks in it (v1.14). */
export function pageRule(settings: KhBookSettings, printShop = false): string {
  const { width, height } = pageSize(settings);
  const shop = printShop ? ` bleed: ${PRINT_SHOP_BLEED_MM}mm; marks: crop;` : "";
  return `@page { size: ${width}mm ${height}mm; margin: ${PAGE_MARGIN_MM}mm;${shop} }`;
}

/** A new chapter's id from its NAME, as the server takes it (a-z, 0-9, -) and not among TAKEN. */
export function chapterId(name: string, taken: string[]): string {
  const base = name.toLowerCase()
    .replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss")
    .replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, ID_MAX - 3) || "kapitel";
  let id = base;
  for (let n = 2; taken.includes(id); n++) id = `${base}-${n}`;
  return id;
}

const firstCategory = (recipe: RecipeOut) => recipe.recipeCategory?.[0]?.name ?? null;

/** The chapters as they are: the stored ones, else one per first category in the order of RECIPES (sorted by category
 * already), the recipes without one in a last chapter OTHERNAME. Every recipe of RECIPES is in exactly one chapter:
 * a recipe new in the cookbook joins the chapter named like its first category, else the last; stale slugs go. */
export function editableChapters(recipes: RecipeOut[], settings: KhBookSettings, otherName: string): KhBookChapter[] {
  const known = new Set(recipes.map(recipe => recipe.slug ?? ""));
  const placed = new Set<string>();
  const once = (slug: string) => known.has(slug) && !placed.has(slug) && !!placed.add(slug);
  const chapters = (settings.chapters ?? []).map(chapter => ({ ...chapter, recipes: chapter.recipes.filter(once) }));
  for (const recipe of [...recipes].sort(byCategoryThenTitle)) {
    const slug = recipe.slug ?? "";
    if (placed.has(slug)) continue;
    const name = firstCategory(recipe) ?? otherName;
    let chapter = chapters.find(own => own.name === name) ?? (settings.chapters ? chapters.at(-1) : undefined);
    if (!chapter) {
      chapter = { id: chapterId(name, chapters.map(own => own.id)), name, image: false, recipes: [] };
      chapters.push(chapter);
    }
    chapter.recipes.push(slug);
    placed.add(slug);
  }
  // the chapter of recipes without a category goes last
  if (!settings.chapters) chapters.sort((a, b) => Number(a.name === otherName) - Number(b.name === otherName));
  return chapters;
}

/** A chapter as the book shows it: its included entries, numbered through the whole book. */
export interface BookChapterView {
  id: string;
  name: string;
  image: boolean;
  entries: BookEntry[];
}

/** The chapters with their entries (ENTRIES: the included recipes, see bookRecipes); ordered A–Z the book is one
 * list without chapter pages. */
export function chapterViews(recipes: RecipeOut[], entries: BookEntry[], settings: KhBookSettings, otherName: string): BookChapterView[] {
  let number = 0;
  const renumber = (list: BookEntry[]) => list.map(entry => ({ ...entry, number: ++number }));
  if (settings.order === "alpha") return [{ id: "", name: "", image: false, entries: renumber(entries) }];
  const bySlug = new Map(entries.map(entry => [entry.recipe.slug ?? "", entry]));
  return editableChapters(recipes, settings, otherName).map(chapter => ({
    id: chapter.id,
    name: chapter.name,
    image: chapter.image,
    entries: renumber(chapter.recipes.flatMap(slug => bySlug.get(slug) ?? [])),
  }));
}

/** One page of the book. */
export type BookPage
  = | { kind: "cover" | "foreword" | "toc" | "back" | "blank" }
    | { kind: "chapter" | "chapter-image"; chapter: BookChapterView; index: number }
    | { kind: "photo"; entry: BookEntry }
    | { kind: "recipe"; entry: BookEntry; photo: boolean };

/** Two pages side by side; null where there is no page (left of the cover, right of the back). */
export interface BookSpread {
  left: BookPage | null;
  right: BookPage | null;
}

const BLANK: BookPage = { kind: "blank" };

/** The layout a recipe gets: its own, else the book's; photo left needs a photo, else it is text only. */
export function layoutOf(settings: KhBookSettings, entry: BookEntry): KhBookLayout {
  const own = recipeSettings(settings, entry.recipe.slug ?? "").layout;
  const layout = own && own !== "default" ? own : settings.layout;
  return layout === "spread" && !entry.photo ? "text" : layout;
}

/** The spreads of the book: the cover alone on the right, foreword and contents, per chapter its picture (or a blank)
 * and its page, the recipes (photo left with the recipe right; other pages two to a spread), the back alone on the
 * left. A page left alone at a chapter's end gets a blank partner, so every chapter starts on a left page. */
export function bookSpreads(settings: KhBookSettings, chapters: BookChapterView[]): BookSpread[] {
  const spreads: BookSpread[] = [];
  if (settings.titlePage) spreads.push({ left: null, right: { kind: "cover" } });
  if (settings.foreword.trim() || settings.toc) {
    spreads.push({ left: settings.foreword.trim() ? { kind: "foreword" } : BLANK, right: settings.toc ? { kind: "toc" } : BLANK });
  }
  const withPages = settings.order !== "alpha";
  const shown = chapters.filter(chapter => chapter.entries.length);
  let pending: BookPage | null = null;
  shown.forEach((chapter, index) => {
    if (withPages) {
      spreads.push({ left: chapter.image ? { kind: "chapter-image", chapter, index } : BLANK, right: { kind: "chapter", chapter, index } });
    }
    for (const entry of chapter.entries) {
      const layout = layoutOf(settings, entry);
      if (layout === "spread") {
        if (pending) spreads.push({ left: pending, right: BLANK });
        pending = null;
        spreads.push({ left: { kind: "photo", entry }, right: { kind: "recipe", entry, photo: false } });
        continue;
      }
      const page: BookPage = { kind: "recipe", entry, photo: layout === "top" && entry.photo };
      if (pending) {
        spreads.push({ left: pending, right: page });
        pending = null;
      }
      else pending = page;
    }
    const last = index === shown.length - 1;
    if (pending && (!last || hasBack(settings))) {
      spreads.push({ left: pending, right: BLANK });
      pending = null;
    }
  });
  if (pending) spreads.push({ left: pending, right: null });
  if (hasBack(settings)) spreads.push({ left: { kind: "back" }, right: null });
  return spreads;
}

/** Whether the book has a back page. */
export function hasBack(settings: KhBookSettings): boolean {
  return !!settings.backText.trim() || settings.backImage;
}

/** The pages in print order: the spreads one after the other, without the missing pages (blanks stay). */
export function printPages(spreads: BookSpread[]): BookPage[] {
  return spreads.flatMap(spread => [spread.left, spread.right]).filter((page): page is BookPage => page !== null);
}

/** The recipes that "+ Rezept hinzufügen" offers: not in the book (EXCLUDE), whose title contains QUERY (any case),
 * in German A–Z order. */
export function recipesToAdd<R extends { slug?: string | null; name?: string | null }>(recipes: R[], exclude: string[], query: string): R[] {
  const wanted = query.trim().toLowerCase();
  const out = new Set(exclude);
  return recipes
    .filter(recipe => !out.has(recipe.slug ?? "") && (recipe.name ?? "").toLowerCase().includes(wanted))
    .sort((a, b) => collator.compare(a.name ?? "", b.name ?? ""));
}

const collator = new Intl.Collator("de");

/** SETTINGS with the recipe SLUG at the end of the chapter CHAPTERID, the chapters made own if they were not (RECIPES:
 * the cookbook's recipes, SLUG among them). */
export function withRecipeInChapter(settings: KhBookSettings, recipes: RecipeOut[], slug: string, chapterId: string, otherName: string): KhBookSettings {
  const chapters = editableChapters(recipes, settings, otherName).map(chapter => ({
    ...chapter,
    recipes: chapter.id === chapterId ? [...chapter.recipes.filter(own => own !== slug), slug] : chapter.recipes.filter(own => own !== slug),
  }));
  return { ...settings, chapters };
}
