// KH: pure helpers of the draft review (D55): the body of an edit made in the preview, the step links after such an
// edit, and which cookbooks stand for exactly one category. Free of Vue, so they are testable without it.
import type { KhStepAmount } from "./api/amounts";
import type { KhCategoryRef, KhRecipeChanges } from "./api/drafts";

export type KhEditTarget = { kind: "name" } | { kind: "ingredient" | "step"; index: number };
export type KhDraftEdit = { name: string } | { ingredient: { index: number; text: string } } | { step: { index: number; text: string } };

// Mealie's filter language for "in this category"; a cookbook made here gets it, one made by hand may carry CONTAINS ALL
const ONE_CATEGORY = /^\s*recipe_category\.id\s+(?:IN|CONTAINS ALL)\s*\[\s*"([^",\s]+)"\s*\]\s*$/;

/** The filter of a cookbook that holds exactly one category. */
export function cookbookFilter(categoryId: string): string {
  return `recipe_category.id IN ["${categoryId}"]`;
}

/** The request body for the new TEXT at TARGET, or null for an empty text. */
export function editBody(target: KhEditTarget, text: string): KhDraftEdit | null {
  const clean = text.trim();
  if (!clean) return null;
  if (target.kind === "name") return { name: clean };
  return target.kind === "ingredient"
    ? { ingredient: { index: target.index, text: clean } }
    : { step: { index: target.index, text: clean } };
}

type Link = Pick<KhStepAmount, "step" | "referenceId" | "text">;

/** The indices of the links the review kept, for the list AFTER an edit: a link is the same one if step, ingredient
 * and text match, equal ones in their order; a link that is gone drops out. */
export function remapLinked(before: Link[], after: Link[], kept: number[]): number[] {
  const key = (link: Link) => `${link.step}|${link.referenceId}|${link.text}`;
  const taken = new Set<number>();
  const places = before.map((link) => {
    const place = after.findIndex((other, i) => !taken.has(i) && key(other) === key(link));
    if (place >= 0) taken.add(place);
    return place;
  });
  return kept.map(index => places[index] ?? -1).filter(place => place >= 0);
}

interface CookbookLike {
  queryFilterString?: string;
}

/** The cookbooks whose filter is exactly one category, each with that category's ID. */
export function oneCategoryCookbooks<T extends CookbookLike>(cookbooks: T[]): { cookbook: T; categoryId: string }[] {
  return cookbooks.flatMap((cookbook) => {
    const categoryId = ONE_CATEGORY.exec(cookbook.queryFilterString ?? "")?.[1];
    return categoryId ? [{ cookbook, categoryId }] : [];
  });
}

/** The item with this name, ignoring case and surrounding spaces; so "+ New cookbook" reuses a category that exists. */
export function findByName<T extends { name: string }>(items: T[], name: string): T | undefined {
  const wanted = name.trim().toLowerCase();
  return items.find(item => item.name.trim().toLowerCase() === wanted);
}

// the id of a category that only has a name yet: the server makes it when the recipe is saved
const PENDING = "new:";

/** The chosen categories plus the one a Notes folder stands for, once: the one of that name (any case), else a
 * proposed new one, else (without the right to organize) none. */
export function withFolderCategory(chosen: KhCategoryRef[], categories: KhCategoryRef[], folder: string, canCreate: boolean): KhCategoryRef[] {
  if (findByName(chosen, folder)) return chosen;
  const found = findByName(categories, folder);
  if (found) return [...chosen, { id: found.id, name: found.name, slug: found.slug }];
  return canCreate ? [...chosen, { id: PENDING + folder, name: folder, slug: "" }] : chosen;
}

/** The changes as the server takes them: a proposed category goes without id and slug. */
export function forApproval(changes: KhRecipeChanges): Partial<KhRecipeChanges> {
  const recipeCategory = changes.recipeCategory?.map(({ id, name, slug }) =>
    id.startsWith(PENDING) ? { name } : { id, name, slug });
  return { ...changes, recipeCategory } as Partial<KhRecipeChanges>;
}

const DRAFT_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/** The draft a recipe page was opened from with "Save and edit" (?edit=true&khDraft=<id>), or null: leaving that editor
 * without saving takes the approval back. Only valid together with edit=true, so a reload after saving does nothing. */
export function draftFlag(query: Record<string, unknown>): string | null {
  const id = query.khDraft;
  return query.edit === "true" && typeof id === "string" && DRAFT_ID.test(id) ? id : null;
}

/** A link as the review shows it: without scheme, "www." and a closing slash, cut at MAX characters. */
export function shortSource(url: string, max = 40): string {
  const bare = url.trim().replace(/^[a-z]+:\/\//i, "").replace(/^www\./i, "").replace(/\/+$/, "");
  return bare.length > max ? `${bare.slice(0, max - 1)}…` : bare;
}

/** The link to open for a source: only http(s) ones, so a draft can never put a script link on the page. */
export function sourceHref(url: string | null | undefined): string | null {
  return url && /^https?:\/\//i.test(url.trim()) ? url.trim() : null;
}

export interface KhLineLike {
  originalText?: string | null;
  display?: string | null;
  note?: string | null;
  food?: { name?: string | null } | null;
}
export type KhJump = { kind: "ingredient"; index: number } | { kind: "steps" };

const INGREDIENT_HINTS = ["ingredient_unused", "amount_unparsed", "amount_unusual"];
const STEP_HINTS = ["time_unusual", "temperature_unusual"];

/** The unused ingredients, which show as one line with a count, apart from every other hint. */
export function groupWarnings<T extends { kind: string }>(warnings: T[]): { unused: T[]; rest: T[] } {
  return {
    unused: warnings.filter(warning => warning.kind === "ingredient_unused"),
    rest: warnings.filter(warning => warning.kind !== "ingredient_unused"),
  };
}

/** Where a hint points in the review: the ingredient line it names (matched by its text), or the steps; null where
 * there is nothing to jump to. */
export function jumpTarget(recipe: { recipeIngredient?: KhLineLike[] }, warning: { kind: string; name: string }): KhJump | null {
  if (STEP_HINTS.includes(warning.kind)) return { kind: "steps" };
  if (!INGREDIENT_HINTS.includes(warning.kind)) return null;
  const wanted = warning.name.trim().toLowerCase();
  if (!wanted) return null;
  const index = (recipe.recipeIngredient ?? []).findIndex(line =>
    [line.originalText, line.display, line.note, line.food?.name].some((text) => {
      const own = (text ?? "").trim().toLowerCase();
      return own !== "" && (own.includes(wanted) || wanted.includes(own));
    }));
  return index >= 0 ? { kind: "ingredient", index } : null;
}
