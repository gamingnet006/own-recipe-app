// KH: the open recipe's amounts for every view of it (D39): what /api/kh/amounts answered, read by Mealie's
// ingredient display and its steps. Free of the request helpers, so Mealie's display and its tests import no API code.
import { computed, ref } from "vue";
import type { KhAmounts } from "./api/amounts";
import { scaleStepText, type KhAmount } from "./amounts";
import { useGlobalI18n } from "~/composables/use-global-i18n";
import type { RecipeIngredient } from "~/lib/api/types/recipe";

/** The last answer for the open recipe; empty until one arrives. */
export const khAmounts = ref<KhAmounts>({ extras: [], stepAmounts: [] });

const extras = computed(() => new Map(khAmounts.value.extras.map(extra => [extra.referenceId, extra])));

/** The range end and fixed mark of an ingredient line of the open recipe, if it has any. */
export function khExtra(referenceId: string | null | undefined): { upper: number | null; fixed: boolean } | undefined {
  const extra = referenceId ? extras.value.get(referenceId) : undefined;
  return extra ? { upper: extra.upper, fixed: extra.fixed } : undefined;
}

const shares = computed(() => new Map((khAmounts.value.stepShares ?? []).map(share => [`${share.step}:${share.referenceId}`, share])));

/** The share of ingredient line REFERENCEID the step at PLACE takes ("die Hälfte der Milch", the rest in "die
 * restlichen Zutaten"); undefined when it takes the whole line or the share is unknown. */
export function khStepShare(place: number, referenceId: string | null | undefined): number | undefined {
  return shares.value.get(`${place}:${referenceId}`)?.fraction;
}

/** The note of a LINE typed as text ("1 l Milch") as the step at PLACE uses it: its amount times the step's share, in
 * the line's own words ("½ l Milch"); undefined for any other line. Text lines never scale with servings, here as in
 * the list, so the share is the only factor. */
export function khShareNote(place: number, line: RecipeIngredient): string | undefined {
  const share = line.quantity ? undefined : shares.value.get(`${place}:${line.referenceId}`);
  if (!share?.amount || !line.note || !line.referenceId) return undefined;
  const { quantity, unit } = share.amount;
  const link = { ...share.amount, step: place, referenceId: line.referenceId, fraction: 1 };
  const amounts = new Map([[line.referenceId, { quantity, unit }]]);
  return scaleStepText(line.note, [link], amounts, share.fraction, useGlobalI18n().locale.value);
}

/** The ingredient LINES linked to the step at PLACE as that step uses them: a line it takes only a share of with that
 * share of its amount (a line typed as text with that share in its note). A range keeps its whole amount, since its end is kept by the line's referenceId. */
export function khStepIngredients(place: number, lines: RecipeIngredient[]): RecipeIngredient[] {
  return lines.map((line) => {
    const note = khShareNote(place, line);
    if (note) return { ...line, note };
    const share = khStepShare(place, line.referenceId);
    return share && line.quantity && !khExtra(line.referenceId)?.upper ? { ...line, quantity: line.quantity * share } : line;
  });
}

/** What a step says of the ingredient lines it is linked to. */
export type KhStepRefs = { ingredientReferences?: { referenceId?: string | null }[] };

/** The ids of the ingredient lines the step STEP at PLACE uses: its own links and the lines the server adds for "alle
 * Zutaten" or "die restlichen Zutaten" in a text edited after saving (stepLinks, D104). */
export function khStepRefIds(place: number, step: KhStepRefs | undefined, editing = false): Set<string> {
  const own = (step?.ingredientReferences ?? []).flatMap(ref => (ref.referenceId ? [ref.referenceId] : []));
  // while editing, steps may have moved since the server worked its links out by place: then only the step's own
  const added = editing ? [] : (khAmounts.value.stepLinks ?? []).filter(link => link.step === place).map(link => link.referenceId);
  return new Set([...own, ...added]);
}

/** The ingredient LINES the step STEP at PLACE uses, as it uses them (khStepIngredients). */
export function khStepLines(place: number, step: KhStepRefs | undefined, lines: RecipeIngredient[]): RecipeIngredient[] {
  const ids = khStepRefIds(place, step);
  return khStepIngredients(place, lines.filter(line => line.referenceId && ids.has(line.referenceId)));
}

/** A step's text for the views at SCALE, its linked amounts scaled; PLACE is the step's place in the recipe, from 0.
 * Without links, or at scale 1, the text as saved. */
export function khStepText(place: number, text: string, ingredients: RecipeIngredient[], scale: number): string {
  const links = khAmounts.value.stepAmounts.filter(link => link.step === place);
  if (!links.length) return text;
  const lines = new Map<string, KhAmount>();
  for (const line of ingredients) {
    if (line.referenceId && line.quantity) {
      lines.set(line.referenceId, { quantity: line.quantity, unit: line.unit, food: line.food?.name, ...khExtra(line.referenceId), upper: null });
    }
  }
  return scaleStepText(text, links, lines, scale, useGlobalI18n().locale.value);
}
