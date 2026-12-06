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

const shares = computed(() => new Map((khAmounts.value.stepShares ?? []).map(share => [`${share.step}:${share.referenceId}`, share.fraction])));

/** The share of ingredient line REFERENCEID the step at PLACE takes ("die Hälfte der Milch", the rest in "die
 * restlichen Zutaten"); undefined when it takes the whole line or the share is unknown. */
export function khStepShare(place: number, referenceId: string | null | undefined): number | undefined {
  return shares.value.get(`${place}:${referenceId}`);
}

/** The ingredient LINES linked to the step at PLACE as that step uses them: a line it takes only a share of with that
 * share of its amount. A range keeps its whole amount, since its end is kept by the line's referenceId. */
export function khStepIngredients(place: number, lines: RecipeIngredient[]): RecipeIngredient[] {
  return lines.map((line) => {
    const share = khStepShare(place, line.referenceId);
    return share && line.quantity && !khExtra(line.referenceId)?.upper ? { ...line, quantity: line.quantity * share } : line;
  });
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
