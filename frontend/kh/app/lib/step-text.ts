// KH: the text of a step as the views show it (D41, D42): the amount of an ingredient in parentheses behind its name,
// and every recognized time wrapped in a span that can be tapped. The stored text never changes.
import { parseTimes, type KhTime } from "./times";
import { ovenBrackets, type Oven } from "./oven";
import { splitUnitWord } from "./shopping-items";
import { splitPictures, withPictures } from "./step-pictures";
import { applyMarks, thermomixMarks, type KhMark } from "./thermomix";
import { khAmounts, khShareNote, khStepRefIds, khStepShare, khStepText, type KhStepRefs } from "./amounts-store";
import { useIngredientTextParser } from "~/composables/recipes/use-recipe-ingredients";
import type { RecipeOut, RecipeIngredient, RecipeStep } from "~/lib/api/types/recipe";

/** An ingredient of the recipe as a step needs it; AMOUNT is html-safe, e.g. "200 g" at the current factor.
 * SHAREAMOUNT gives the amount of a FRACTION (0 to 1) of it in the same format. */
export interface KhStepIngredient {
  referenceId: string;
  names: string[];
  amount: string | null;
  shareAmount?: (fraction: number) => string | null;
}

type StepReferences = KhStepRefs & { text?: string };

/** Whether STEP at PLACE uses the ingredient REFERENCEID. */
function references(place: number, step: StepReferences | undefined, referenceId: string): boolean {
  return khStepRefIds(place, step).has(referenceId);
}

/** The place of the one step that references REFERENCEID; null if no step or several do (then no amount is
 * shown, since the whole amount would not fit one step). */
export function onlyStepOf(referenceId: string, steps: StepReferences[]): number | null {
  const places = steps.flatMap((step, place) => (references(place, step, referenceId) ? [place] : []));
  return places.length === 1 ? places[0]! : null;
}

/** A pattern for the first whole-word, case-insensitive appearance of one of NAMES; longer names first, so
 * "Eier" wins over "Ei". */
function wholeWord(names: string[]): RegExp {
  const escaped = names.filter(Boolean).sort((a, b) => b.length - a.length).map(n => n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  return new RegExp(`(?<![\\p{L}\\d])(?:${escaped.join("|")})(?![\\p{L}\\d])`, "iu");
}

// Words that name a part of an ingredient right before its name (German and English), as regex sources.
const FRACTION_PHRASES: [string, number][] = [
  ["drei viertel|three quarters?", 3 / 4],
  ["zwei drittel|two thirds?", 2 / 3],
  ["ein drittel|a third", 1 / 3],
  ["ein viertel|a quarter", 1 / 4],
  ["(?:die )?hälfte|half|½|1/2", 1 / 2],
  ["⅓|1/3", 1 / 3],
  ["⅔|2/3", 2 / 3],
  ["¼|1/4", 1 / 4],
  ["¾|3/4", 3 / 4],
];
const REMAINDER_WORDS = "rest|restliche[nmrs]?|übrige[nmrs]?|remaining";
/** How many words may stand between such a phrase and the ingredient name ("die Hälfte vom Mehl"). */
const PHRASE_GAP_WORDS = 3;
/** Marks "the rest" in place of a fraction. */
const REST = "rest";

/** NAMES plus their genitive forms ("Mehl" gives "Mehls", "Mehles"). */
function withGenitive(names: string[]): string[] {
  return names.filter(Boolean).flatMap(n => [n, `${n}s`, `${n}es`]);
}

/** What the text right before the first appearance of one of NAMES in TEXT says about the part: a fraction of the
 * whole, REST, or null; END is where the name ends. Null if the name does not appear. */
function partNamed(text: string, names: string[]): { part: number | typeof REST | null; end: number } | null {
  const words = readable(text);
  const match = wholeWord(withGenitive(names)).exec(words);
  if (!match) return null;
  const before = words.slice(0, match.index);
  const gap = `(?:\\s+\\p{L}+){0,${PHRASE_GAP_WORDS}}\\s+$`;
  const ends = (words: string) => new RegExp(`(?<![\\p{L}\\d])(?:${words})${gap}`, "iu").test(before);
  const phrase = FRACTION_PHRASES.find(([words]) => ends(words));
  return { part: phrase ? phrase[1] : ends(REMAINDER_WORDS) ? REST : null, end: match.index + match[0].length };
}

/** The fraction of an ingredient that step PLACE (text TEXT) names and the end of its name there; null if the
 * step names none, or the rest after earlier steps that did not all name their share. */
function namedShare(
  referenceId: string,
  names: string[],
  place: number,
  text: string,
  steps: StepReferences[],
): { fraction: number; end: number } | null {
  let used: number | null = 0; // null once an earlier step named no share, so the rest is unknown
  for (let i = 0; i < place; i++) {
    if (!references(i, steps[i], referenceId)) continue;
    const part = partNamed(steps[i]!.text ?? "", names)?.part ?? null;
    used = part === null || used === null ? null : used + (part === REST ? 1 - used : part);
  }
  const named = partNamed(text, names);
  if (!named || named.part === null) return null;
  const fraction = named.part === REST ? (used === null ? 0 : 1 - used) : named.part;
  return fraction > 0 ? { fraction, end: named.end } : null;
}

/** Where in TEXT (step PLACE) INGREDIENT's amount goes and which: the whole amount for an ingredient of this step
 * only, the share the text names for one of several steps; null if none applies. */
function amountSpot(ingredient: KhStepIngredient, place: number, text: string, steps: StepReferences[]): { end: number; amount: string } | null {
  if (onlyStepOf(ingredient.referenceId, steps) === place) {
    const match = wholeWord(ingredient.names).exec(text);
    return match && ingredient.amount ? { end: match.index + match[0].length, amount: ingredient.amount } : null;
  }
  if (!references(place, steps[place], ingredient.referenceId)) return null;
  const share = namedShare(ingredient.referenceId, ingredient.names, place, text, steps);
  const amount = share && ingredient.shareAmount?.(share.fraction);
  return share && amount ? { end: share.end, amount } : null;
}

const ADDRESS = /<\/?[a-z][^>]*>|(?:!\[[^\]]*)?\]\([^)]*\)|https?:\/\/\S+/giu;
/** TEXT with its tags, addresses and names of pictures blanked out, as long as before. The views search in it, since a
 * mark in the address of a picture ("butter.jpg") or a link breaks it. */
const readable = (text: string) => text.replace(ADDRESS, part => "_".repeat(part.length));

/** The marks for the Thermomix settings in TEXT (already scaled), a step of the recipe with STEPS. */
function settingMarks(text: string, steps: StepReferences[]): KhMark[] {
  return thermomixMarks(text, parseTimes(text), [text, ...steps.map(step => step.text ?? "")]);
}

/** TEXT (already scaled) of step PLACE for display: HTML-wrapped times (TIMES[i] belongs to the i-th
 * "kh-time" span), the settings of a Thermomix with their symbols, the bracket for the reader's OVEN behind each oven
 * temperature (none for null), and amounts behind the names of ingredients that only this step uses and that have no
 * step amount (LINKEDIDS) in it already. An ingredient of several steps gets an amount where the text
 * names its share ("die Hälfte des Mehls"). The pictures stand above or below the words. Markdown stays as written. */
export function stepDisplay(
  place: number,
  text: string,
  ingredients: KhStepIngredient[],
  steps: StepReferences[],
  linkedIds: Set<string>,
  oven: Oven | null = null,
): { html: string; times: KhTime[] } {
  const { words: written, pictures } = splitPictures(text);
  const words = readable(written);
  const times = parseTimes(words);
  const settings = settingMarks(words, steps);
  const inSetting = (at: number) => settings.some(({ start, end }) => start < at && at <= end);
  const marks: KhMark[] = [...settings];
  const insert = (at: number, html: string) => marks.push({ start: at, end: at, html });
  for (const { start, end } of times.filter(time => !inSetting(time.end))) {
    insert(start, "<span class=\"kh-time\">");
    insert(end, "</span>");
  }
  for (const ingredient of ingredients) {
    if (!ingredient.amount || !ingredient.names.length || linkedIds.has(ingredient.referenceId)) continue;
    const spot = amountSpot(ingredient, place, words, steps);
    if (spot && !inSetting(spot.end)) insert(spot.end, ` <span class="kh-amount">(${spot.amount})</span>`);
  }
  for (const { at, text: bracket } of oven ? ovenBrackets(words, oven) : []) {
    if (!inSetting(at)) insert(at, ` <span class="kh-amount">${bracket.trimStart()}</span>`);
  }
  return { html: withPictures(applyMarks(written, marks), pictures), times };
}

/** The index of the time (among the ".kh-time" elements of CONTAINER) that TARGET lies in; -1 if it lies in none. */
export function timeIndex(target: EventTarget | null, container: HTMLElement): number {
  if (!(target instanceof Node)) return -1;
  return [...container.querySelectorAll(".kh-time")].findIndex(span => span.contains(target));
}

/** A duration as the timer label writes it: "45 Sek", "20 Min", "1 h 30 Min". */
function labelDuration(seconds: number): string {
  if (seconds < 60) return `${seconds} Sek`;
  const minutes = Math.round(seconds / 60);
  const hours = Math.floor(minutes / 60);
  return hours ? `${hours} h${minutes % 60 ? ` ${minutes % 60} Min` : ""}` : `${minutes} Min`;
}

/** The name of a timer of SECONDS started in step PLACE (0-based), "Schritt 3 · 20 Min"; T is the translation function. */
export function timerLabel(place: number, seconds: number, t: (key: string, values: Record<string, string | number>) => string): string {
  return t("kh.timer.label", { n: place + 1, time: labelDuration(seconds) });
}

/** An ingredient as the step view lists it under "Du brauchst:". */
export interface KhNeed {
  referenceId: string;
  name: string;
  names: string[];
  amount: string | null;
  shareAmount?: (fraction: number) => string | null;
}

/** The entries of the "Du brauchst:" line of step PLACE ("200 g Butter", amount first like the ingredient list): the
 * ingredients the step references, with the amount for those no other step uses, or the share the step takes (from
 * the server, else as the step text names it: "125 g Mehl"); else the name alone (the whole amount would not fit one of several steps). */
export function stepNeeds(place: number, step: StepReferences, needs: KhNeed[], steps: StepReferences[]): string[] {
  const referenced = khStepRefIds(place, step);
  return needs
    .filter(need => referenced.has(need.referenceId))
    .map((need) => {
      if (onlyStepOf(need.referenceId, steps) === place) return need.amount ? `${need.amount} ${need.name}` : need.name;
      const share = khStepShare(place, need.referenceId) ?? namedShare(need.referenceId, need.names, place, step.text ?? "", steps)?.fraction;
      const amount = share && need.shareAmount?.(share);
      return amount ? `${amount} ${need.name}` : need.name;
    });
}

type TextParser = ReturnType<typeof useIngredientTextParser>;

/** The shown amount ("200 g") of ingredient LINE at SCALE through PARSER; null without a quantity. */
function lineAmount(parser: TextParser, line: RecipeIngredient, scale: number): string | null {
  const { quantity, unit } = parser.useParsedIngredientText(line, scale, false);
  return quantity ? `${quantity} ${unit ?? ""}`.trim() : null;
}

/** The "Du brauchst:" entries of step STEP at place PLACE of RECIPE at SCALE. PARSER needs Vuetify's locale: a
 * component makes it in its setup and passes it, since a computed may run outside rendering (a direct page load). */
export function khStepNeeds(place: number, step: RecipeStep, recipe: RecipeOut, scale: number, parser: TextParser): string[] {
  const needs = (recipe.recipeIngredient ?? []).flatMap((line): KhNeed[] => {
    // a line without a food may start with its unit ("g Zucker", amount in the quantity): the unit joins the amount
    const loose = line.food || line.unit || !line.note ? null : splitUnitWord(line.note);
    const name = line.food?.name ?? loose?.rest ?? line.note;
    if (!line.referenceId || !name) return [];
    const amount = (fraction: number) => {
      const shown = lineAmount(parser, line, scale * fraction);
      return shown && loose ? `${shown} ${loose.unit.abbreviation || loose.unit.name}` : shown;
    };
    const shown = khShareNote(place, line) ?? name; // a line typed as text names its share itself ("½ l Milch")
    return [{ referenceId: line.referenceId, name: shown, names: [name, line.food?.pluralName ?? ""], amount: amount(1), shareAmount: amount }];
  });
  return stepNeeds(place, step, needs, recipe.recipeInstructions ?? []);
}

/** The times of step PLACE in the order its text shows them, matching khStepDisplay's times. Needs no Vuetify locale,
 * so a click handler can call it (the display's amount text can only be built while a component renders). */
export function khStepTimes(place: number, step: RecipeStep, recipe: RecipeOut, scale: number): KhTime[] {
  return parseTimes(readable(khStepText(place, step.text, recipe.recipeIngredient ?? [], scale)));
}

/** Step STEP at place PLACE of RECIPE at SCALE as Mealie's own print view shows it: scaled amounts and the symbols of
 * Thermomix settings, without our amounts in parentheses and timers. */
export function khStepPrint(place: number, step: RecipeStep, recipe: RecipeOut, scale: number): string {
  const { words, pictures } = splitPictures(khStepText(place, step.text, recipe.recipeIngredient ?? [], scale));
  return withPictures(applyMarks(words, settingMarks(readable(words), recipe.recipeInstructions ?? [])), pictures);
}

/** The one entry point for every view: step STEP at place PLACE of RECIPE at SCALE, with the amounts of
 * Phase 3 scaled first, then amounts, times and the OVEN's temperature brackets added (OVEN null: no brackets).
 * Call it while a component renders only: the amount text needs Vuetify's locale. */
export function khStepDisplay(place: number, step: RecipeStep, recipe: RecipeOut, scale: number, oven: Oven | null = null): { html: string; times: KhTime[] } {
  const lines = recipe.recipeIngredient ?? [];
  const parser = useIngredientTextParser();
  const ingredients = lines.flatMap((line): KhStepIngredient[] => {
    if (!line.referenceId || !line.food) return [];
    return [{
      referenceId: line.referenceId,
      names: [line.food.name, line.food.pluralName ?? ""],
      amount: lineAmount(parser, line, scale),
      shareAmount: fraction => lineAmount(parser, line, scale * fraction),
    }];
  });
  const linkedIds = new Set(khAmounts.value.stepAmounts.filter(link => link.step === place).map(link => link.referenceId));
  return stepDisplay(place, khStepText(place, step.text, lines, scale), ingredients, recipe.recipeInstructions ?? [], linkedIds, oven);
}
