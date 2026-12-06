// KH: the recipe view's arithmetic (D38): the times shown as tiles, what the amount stepper starts from and when it is
// offered, a step of one whole piece or serving as Mealie's scale, the words after the amount, and the source as a link
// to the original. Testable without Vue.
import { recipeTimeDisplay } from "~/composables/recipes/use-recipe-time";

export type KhTimeKey = "prep" | "perform" | "total";

interface Times {
  prepTime?: string | null;
  performTime?: string | null;
  totalTime?: string | null;
  prepTimeSeconds?: number | null;
  performTimeSeconds?: number | null;
  totalTimeSeconds?: number | null;
}

interface Amount {
  recipeYieldQuantity?: number | null;
  recipeYield?: string | null;
  recipeServings?: number | null;
}

/** The recipe's times in the order of the tiles, only those it has, written out as Mealie does. */
export function recipeTimes(recipe: Times, locale: string): { key: KhTimeKey; value: string }[] {
  const times: [KhTimeKey, number | null | undefined, string | null | undefined][] = [
    ["prep", recipe.prepTimeSeconds, recipe.prepTime],
    ["perform", recipe.performTimeSeconds, recipe.performTime],
    ["total", recipe.totalTimeSeconds, recipe.totalTime],
  ];
  return times
    .map(([key, seconds, text]) => ({ key, value: recipeTimeDisplay(seconds, text, locale) }))
    .filter(time => time.value);
}

/** What the amount stepper starts from: the yield ("12 pieces"), else the servings, else 0 for no stepper. */
export function scaleBase(recipe: Amount): number {
  return recipe.recipeYieldQuantity || recipe.recipeServings || 0;
}

/** Whether scaling changes anything: imported ingredients stay text without an amount until they are parsed. */
export function scalesAmounts(recipe: { recipeIngredient?: { quantity?: number | null }[] }): boolean {
  return (recipe.recipeIngredient ?? []).some(ingredient => !!ingredient.quantity);
}

/** The servings one step up or down from SHOWN: whole ones from one up, halves below one (1 → ½ → ¼ ...) and back
 * (¼ → ½ → 1), with no limit either way. */
export function stepServings(shown: number, delta: 1 | -1): number {
  const value = Number(shown.toFixed(6)); // rounded like Mealie's display, so 6.9999… counts as 7
  if (!(value > 0)) return 1; // an emptied or broken field starts again at one
  if (delta > 0) return value < 1 ? Math.min(value * 2, 1) : Math.floor(value) + 1;
  return value > 1 ? Math.ceil(value) - 1 : value / 2;
}

/** Mealie's scale for one more or one less serving or piece than shown now (see stepServings). */
export function stepScale(base: number, scale: number, delta: 1 | -1): number {
  return stepServings(base * scale, delta) / base;
}

/** The recipe's source as a link to open, only for a web address: a source is free text and may hold anything else. */
export function sourceLink(url: string | null | undefined): string {
  const link = url?.trim() ?? "";
  return /^https?:\/\//i.test(link) ? link : "";
}

/** The words after the amount: the yield's own ("pieces"), else serving(s) for AMOUNT and a yield text without number. */
export function scaleLabel(recipe: Amount, amount: number, t: (key: string, count: number) => string): string {
  const text = recipe.recipeYield?.trim() ?? "";
  if (recipe.recipeYieldQuantity || !recipe.recipeServings) return text;
  return [t("kh.recipe.servings", amount), text].filter(Boolean).join(" · ");
}
