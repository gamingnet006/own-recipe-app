// KH: the amounts' API (D39) as a Mealie API class: a saved recipe's range ends, fixed lines and links in the steps.
// The types are written by hand like the drafts' (mealie/kh/amounts/schemas.py).
import type { KhUnit } from "../amounts";
import { BaseAPI } from "~/lib/api/base/base-clients";

/** An ingredient line's range end or its mark that it never scales, by the line's referenceId. */
export interface KhIngredientExtra {
  referenceId: string;
  upper: number | null;
  fixed: boolean;
}

/** An amount in a step's text linked to an ingredient, as a fraction of its amount; STEP is the step's place, from 0. */
export interface KhStepAmount {
  step: number;
  start: number;
  end: number;
  text: string;
  referenceId: string;
  fraction: number;
}

/** The amount in a text-only line's own text ("1 l" at 0–3 in "1 l Milch") and what it is. */
export interface KhLineAmount {
  start: number;
  end: number;
  text: string;
  quantity: number;
  unit: KhUnit | null;
}

/** The share of an ingredient line the step at place STEP takes where it is not the whole line ("die Hälfte der Milch");
 * AMOUNT only for a line typed as text, so the share shows in its words. */
export interface KhStepShare {
  step: number;
  referenceId: string;
  fraction: number;
  amount?: KhLineAmount | null;
}

/** A line the step at place STEP uses without a link of its own ("alle Zutaten" in a text edited after saving). */
export interface KhStepLink {
  step: number;
  referenceId: string;
}

export interface KhAmounts {
  extras: KhIngredientExtra[];
  stepAmounts: KhStepAmount[];
  stepShares?: KhStepShare[]; // only a saved recipe's answer has them
  stepLinks?: KhStepLink[]; // only a saved recipe's answer has them
}

/** What a draft carries under khAmounts in its recipe JSON; the review may unlink a step link before approving. */
export interface KhDraftAmounts {
  extras: KhIngredientExtra[];
  stepAmounts: (KhStepAmount & { linked: boolean })[];
}

/** A line typed on the shopping page, read: amount, unit and food of the group (ids), the article's name and the rest. */
export interface KhShoppingLine {
  quantity: number | null;
  unitId: string | null;
  /** a standard unit (g, kg, ml, l) the group lacks: have it made with ensureUnit */
  unitAbbreviation: string | null;
  foodId: string | null;
  name: string;
  note: string;
}

export class KhAmountsApi extends BaseAPI {
  /** The amounts of a recipe of the user's group. */
  async get(recipeId: string) {
    return await this.requests.get<KhAmounts>(`/api/kh/amounts/${recipeId}`);
  }

  /** The amounts of the recipe behind the share link TOKEN, without a login (D115). */
  async getShared(token: string) {
    return await this.requests.get<KhAmounts>(`/api/kh/amounts/shared/${token}`);
  }

  /** Reads a typed shopping line (D60) with the group's units and foods. */
  async parseLine(text: string) {
    return await this.requests.post<KhShoppingLine, { text: string }>("/api/kh/amounts/parse-line", { text });
  }
}
