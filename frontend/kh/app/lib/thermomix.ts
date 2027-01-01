// KH: the settings of a Thermomix, or a machine like it, in a step (D119): "3 Min./120 °C/Stufe 1" is shown as marks with
// a symbol in front of each word (kh-thermomix.css). Pure functions; the stored text never changes.
import type { KhTime } from "./times";

/** A part of a step text that is shown as HTML instead: START to END, or an insert where both are the same. */
export interface KhMark {
  start: number;
  end: number;
  html: string;
}

/** A setting in a text; KIND picks its symbol, LABEL is the word beside it. */
interface Setting {
  start: number;
  end: number;
  kind: string;
  label: string;
}

// What only a recipe for such a machine says. Without it a text stays as written: "Stufe 6" is a hob's, too.
const MACHINE = /Mixtopf|Linkslauf|Sanftrührstufe|Teig(?:knet)?stufe|Modus ["„“”]?Teig|Varoma|Thermomix|(?:Min|Sek|sec)\p{L}*\.?\s*[/|](?:[^/|\n]{1,20}[/|])?\s*(?:(?:Knet)?stufe|St\.|Turbo|speed|reverse|gentle stir|dough mode)/iu;

const QUOTE = "[\"„“”]"; // Rezeptwelt writes the name of a symbol in quotes: "Linkslauf"
const SPEED = "\\d{1,2}(?:[.,]\\d)?";
/** A pattern for SOURCE as whole words; its group 1 is the label. */
const words = (source: string) => new RegExp(`(?<![\\p{L}\\d-])${source}(?![\\p{L}\\d-])`, "giu");

const SETTINGS: [string, RegExp][] = [
  ["temp", /(?<![\p{L}\d.,-])((?:1[0-6]\d|[3-9]\d)\s*(?:°(?:\s*C)?|Grad))(?![\p{L}\d])/giu], // at most 160 °C, more is an oven's
  ["speed", new RegExp(`(?<![\\p{L}\\d-]|Gas(?:herd|ofen)?:?\\s*)((?:Stufe|speed|(?<=[/|]\\s*)St\\.)\\s*${SPEED}(?:\\s*[-–]\\s*${SPEED})*|Turbo)(?![\\p{L}\\d])`, "giu")],
  ["reverse", words(`${QUOTE}?(Linkslauf(?:\\s+aus)?|reverse(?:\\s+off)?)${QUOTE}?`)],
  ["soft", words(`(?:(?:Stufe|speed)\\s*)?${QUOTE}?(Sanftrührstufe|gentle stir(?: setting)?)${QUOTE}?`)],
  // "Teig kneten" is the setting only in quotes or after "Modus", else somebody kneads by hand
  ["dough", words(`(?:Stufe\\s*)?(?:${QUOTE}?\\s*Modus\\s*)?${QUOTE}?((?:Teig|Teigknet|Knet)stufe|dough mode|(?<=${QUOTE}|Modus )Teig kneten)${QUOTE}{0,2}`)],
  ["varoma", words(`${QUOTE}?(Varoma)${QUOTE}?`)],
];
const BOWL = words(`${QUOTE}?(Mixtopf|mixing bowl)(?:\\s+geschlossen(?=${QUOTE}))?${QUOTE}?`);

// What may stand between two settings of one go, on one line; slashes alone are dropped, the marks do their work.
const BETWEEN = /^[ \t\u00a0/|,]*(?:(?:auf|bei|im|mit|und|in|at|on|and) )?$/iu;
const SLASHES = /^[ \t\u00a0/|]*$/;

/** What PATTERN finds in TEXT, as settings of KIND. */
function find(text: string, kind: string, pattern: RegExp): Setting[] {
  return [...text.matchAll(pattern)].map(m => ({ start: m.index, end: m.index + m[0].length, kind, label: m[1]! }));
}

/** The mark for SETTING up to END, with GAP behind it; a time stays one that starts a timer when tapped. */
function mark({ start, kind, label }: Setting, end: number, gap = ""): KhMark {
  return { start, end, html: `<span class="${kind === "time" ? "kh-time " : ""}kh-tm-${kind}">${label}</span>${gap}` };
}

/** The marks for the settings in TEXT, whose durations are TIMES; none unless the recipe (the texts of all its STEPS)
 * is for such a machine. A time or a temperature is a setting only next to one that only the machine has, so waiting
 * and baking stay plain. */
export function thermomixMarks(text: string, times: KhTime[], steps: string[]): KhMark[] {
  const spaced = (written: string) => written.replaceAll("\u2060", " "); // Cookidoo joins its settings with this sign
  if (!steps.some(step => MACHINE.test(spaced(step)))) return [];
  text = spaced(text);
  // a time keeps its number to itself: "Stufe 1 - 2 Min." would show the 2 twice
  const rest = times.reduce((left, { start, end }) => left.slice(0, start) + "_".repeat(end - start) + left.slice(end), text);
  const settings = [
    ...times.map(({ start, end, text: label }) => ({ start, end, kind: "time", label })),
    ...SETTINGS.flatMap(([kind, pattern]) => find(rest, kind, pattern)),
  ].sort((a, b) => a.start - b.start);
  const goes: Setting[][] = [];
  for (const setting of settings) {
    const go = goes.at(-1);
    if (go && BETWEEN.test(text.slice(go.at(-1)!.end, setting.start))) go.push(setting);
    else goes.push([setting]);
  }
  const marks = goes.filter(go => go.some(({ kind }) => kind !== "time" && kind !== "temp")).flatMap(go => go.map((setting, i) => {
    const next = go[i + 1];
    return next && SLASHES.test(text.slice(setting.end, next.start)) ? mark(setting, next.start, " ") : mark(setting, setting.end);
  }));
  return [...marks, ...find(text, "bowl", BOWL).map(bowl => mark(bowl, bowl.end))];
}

/** TEXT with MARKS in it. From the end, so earlier offsets stay valid; at the same offset a replacement goes before the
 * inserts, which keep their order. */
export function applyMarks(text: string, marks: KhMark[]): string {
  const fromEnd = [...marks].sort((a, b) => b.start - a.start || b.end - a.end);
  return fromEnd.reduce((html, { start, end, html: part }) => html.slice(0, start) + part + html.slice(end), text);
}
