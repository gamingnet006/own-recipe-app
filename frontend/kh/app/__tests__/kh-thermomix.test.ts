// KH: tests for the Thermomix settings in a step (D119): which words become a mark with a symbol, and what stays as
// written, above all in every recipe that is not for such a machine.
import { readFileSync } from "node:fs";
import { describe, expect, test, vi } from "vitest";
import type { Oven } from "../lib/oven";
import { khStepPrint, stepDisplay, type KhStepIngredient } from "../lib/step-text";
import type { RecipeOut } from "~/lib/api/types/recipe";

// the amounts of a text line are written in the reader's language, which needs no Vue setup here
vi.mock("~/composables/use-global-i18n", () => ({ useGlobalI18n: () => ({ locale: { value: "de-DE" }, t: (key: string) => key }) }));

/** A step that names the machine, for recipes whose tested step does not. */
const MACHINE_STEP = "Zwiebel in den Mixtopf geben.";

/** The step TEXT of a recipe with the steps OTHERS as a view shows it, written short: "[speed Stufe 5]" is a mark
 * with its symbol, "<10 Min.>" a plain time. */
function shown(text: string, others: string[] = [], oven: Oven | null = null, ingredients: KhStepIngredient[] = []): string {
  const steps = [text, ...others].map((text, i) => ({ text, ingredientReferences: i ? [] : ingredients }));
  return stepDisplay(0, text, ingredients, steps, new Set(), oven).html
    .replace(/<span class="kh-time kh-tm-time">(.*?)<\/span>/g, "[time $1]")
    .replace(/<span class="kh-tm-(\w+)">(.*?)<\/span>/g, "[$1 $2]")
    .replace(/<span class="kh-time">(.*?)<\/span>/g, "<$1>")
    .replace(/<span class="kh-amount">(.*?)<\/span>/g, "$1");
}

describe("settings of a Thermomix", () => {
  test("time, temperature and speed stand side by side, without the slashes", () => {
    expect(shown("3 Min./120 °C/Stufe 1 andünsten")).toBe("[time 3 Min.] [temp 120 °C] [speed Stufe 1] andünsten");
    expect(shown("2 Min. / 37° / Stufe 2,5 verrühren")).toBe("[time 2 Min.] [temp 37°] [speed Stufe 2,5] verrühren");
    expect(shown("10 Sek./Stufe 5-8 mahlen, 2 Sek./Turbo")).toBe("[time 10 Sek.] [speed Stufe 5-8] mahlen, [time 2 Sek.] [speed Turbo]");
  });

  test("reverse, gentle stirring, Varoma, the dough setting and the bowl", () => {
    expect(shown("20 Min./98 Grad/Linkslauf/Sanftrührstufe garen")).toBe("[time 20 Min.] [temp 98 Grad] [reverse Linkslauf] [soft Sanftrührstufe] garen");
    expect(shown("25 Min./Varoma/Stufe 1 garen")).toBe("[time 25 Min.] [varoma Varoma] [speed Stufe 1] garen");
    expect(shown("Mehl in den Mixtopf geben, 3 Min./Teigstufe kneten")).toBe("Mehl in den [bowl Mixtopf] geben, [time 3 Min.] [dough Teigstufe] kneten");
    expect(shown("3 Min./Stufe Teigstufe kneten")).toBe("[time 3 Min.] [dough Teigstufe] kneten");
    expect(shown("Linkslauf aus, 5 Sek./Stufe 3 rühren")).toBe("[reverse Linkslauf aus], [time 5 Sek.] [speed Stufe 3] rühren");
  });

  test("the names of the symbols as Rezeptwelt writes them, in quotes", () => {
    expect(shown("Möhren in den \"Mixtopf geschlossen\" geben, 8 Min/Varoma/ \"Linkslauf\" /Stufe \"Sanftrührstufe\" andünsten")).toBe(
      "Möhren in den [bowl Mixtopf] geben, [time 8 Min] [varoma Varoma] [reverse Linkslauf] [soft Sanftrührstufe] andünsten",
    );
    expect(shown("4 Min / \" Modus „Teig kneten“\" kneten")).toBe("[time 4 Min] [dough Teig kneten] kneten");
  });

  test("other ways to write a setting", () => {
    expect(shown("3 Sek./St. 5, 8 Min./Varoma/ St. 1-2")).toBe("[time 3 Sek.] [speed St. 5], [time 8 Min.] [varoma Varoma] [speed St. 1-2]");
    expect(shown("4 Min /Knetstufe kneten")).toBe("[time 4 Min] [dough Knetstufe] kneten");
    expect(shown("3 Min. | 37Grad | Stufe 2")).toBe("[time 3 Min.] [temp 37Grad] [speed Stufe 2]");
    expect(shown("18 Min.\u2060/\u206090°C\u2060/\u2060Stufe 1,5 erwärmen")).toBe("[time 18 Min.] [temp 90°C] [speed Stufe 1,5] erwärmen");
    expect(shown("In 4 St. 2 cm dick schneiden", [MACHINE_STEP])).toBe("In 4 St. 2 cm dick schneiden");
    expect(shown("10 Min. auf Knetstufe kneten")).toBe("<10 Min.> auf Knetstufe kneten"); // any kneading machine
  });

  test("English recipes", () => {
    expect(shown("Chop 5 sec/speed 5, then cook 10 min/100°C/reverse/speed 1")).toBe(
      "Chop [time 5 sec] [speed speed 5], then cook [time 10 min] [temp 100°C] [reverse reverse] [speed speed 1]",
    );
    expect(shown("Reverse off, 3 min/dough mode")).toBe("[reverse Reverse off], [time 3 min] [dough dough mode]");
  });

  test("words and commas between two settings stay", () => {
    expect(shown("10 Sekunden auf Stufe 4 verrühren", [MACHINE_STEP])).toBe("[time 10 Sekunden] auf [speed Stufe 4] verrühren");
    expect(shown("5 Sek./Stufe 5, 3 Min./100 °C/Stufe 2")).toBe("[time 5 Sek.] [speed Stufe 5], [time 3 Min.] [temp 100 °C] [speed Stufe 2]");
  });

  test("a line break ends the settings", () => {
    expect(shown("5 Sek./Stufe 5\n10 Min. ruhen lassen")).toBe("[time 5 Sek.] [speed Stufe 5]\n<10 Min.> ruhen lassen");
  });

  test("waiting and baking keep their plain time and temperature", () => {
    expect(shown("Im Mixtopf 30 Min. gehen lassen, dann 20 Min. bei 200 °C backen")).toBe(
      "Im [bowl Mixtopf] <30 Min.> gehen lassen, dann <20 Min.> bei 200 °C backen",
    );
    expect(shown("10 Sek./Stufe 5, bei 180 °C 20 Min. backen")).toBe("[time 10 Sek.] [speed Stufe 5], bei 180 °C <20 Min.> backen");
  });

  test("a time keeps its number, which is no speed as well", () => {
    expect(shown("Stufe 1 - 2 Min. rühren", [MACHINE_STEP])).toBe("Stufe <1 - 2 Min.> rühren");
    expect(shown("Stufe 1,5 Min. rühren", [MACHINE_STEP])).toBe("Stufe <1,5 Min.> rühren");
  });

  test("the address of a picture or a link stays whole", () => {
    const step = "Umfüllen.<img src=\"/assets/mixtopf.jpg\"/> ![Mixtopf](/a.jpg) [Anleitung](https://example.com/Varoma)";
    expect(shown(step, [MACHINE_STEP])).toBe(step);
  });

  test("only whole words", () => {
    const text = "Mixtopfdeckel abnehmen, Varoma-Behälter aufsetzen, Gas: Stufe 3";
    expect(shown(text, [MACHINE_STEP])).toBe(text);
  });
});

test("a recipe without such a machine stays as written", () => {
  for (const text of ["E-Herd: 200 °C/Umluft: 175 °C/Gas: Stufe 3", "Auf Stufe 6 scharf anbraten", "Reverse the cake into a mixing bowl"]) {
    expect(shown(text)).toBe(text);
  }
  expect(shown("10 Min. auf Stufe 2 köcheln")).toBe("<10 Min.> auf Stufe 2 köcheln");
});

test("every kind of setting has its symbol", () => {
  const css = readFileSync("kh/app/assets/kh-thermomix.css", "utf8");
  const text = "In den Mixtopf geben, 3 Min./100 °C/Linkslauf/Stufe 1, 3 Min./Varoma/Sanftrührstufe, 3 Min./Teigstufe";
  const kinds = new Set([...shown(text).matchAll(/\[(\w+) /g)].map(m => m[1]));
  expect([...kinds].sort()).toEqual(["bowl", "dough", "reverse", "soft", "speed", "temp", "time", "varoma"]);
  for (const kind of kinds) expect(css).toMatch(new RegExp(`\\.kh-tm-${kind} \\{[^}]*--kh-symbol: url\\("data:image/svg\\+xml,`));
});

test("Mealie's own print view shows the symbols too, without timers", () => {
  const steps = [{ text: "10 Min. ruhen, 3 Min./Teigstufe kneten" }];
  const html = khStepPrint(0, steps[0]!, { recipeInstructions: steps, recipeIngredient: [] } as unknown as RecipeOut, 1);
  expect(html).toBe("10 Min. ruhen, <span class=\"kh-time kh-tm-time\">3 Min.</span> <span class=\"kh-tm-dough\">Teigstufe</span> kneten");
  expect(readFileSync("app/components/Domain/Recipe/RecipePrintView.vue", "utf8")).toContain(":source=\"khStepPrint(");
});

describe("together with the other marks of a step", () => {
  test("the times stay in order, so a tap starts the right timer", () => {
    const text = "10 Min. ruhen, 3 Min./Teigstufe kneten, 20 Min. backen";
    const { html, times } = stepDisplay(0, text, [], [{ text }], new Set());
    expect(html.match(/class="kh-time[ "]/g)).toHaveLength(3);
    expect(times.map(t => t.seconds)).toEqual([600, 180, 1200]);
  });

  test("no oven bracket behind the temperature of the machine", () => {
    expect(shown("3 Min./120 °C/Stufe 1 dünsten, dann bei 180 °C backen", [], "fan")).toBe(
      "[time 3 Min.] [temp 120 °C] [speed Stufe 1] dünsten, dann bei 180 °C (Umluft 160 °C) backen",
    );
  });

  test("amounts go behind an ingredient, never into a setting", () => {
    const named = (name: string): KhStepIngredient => ({ referenceId: name, names: [name], amount: "200 g" });
    expect(shown("Butter 3 Min./100 °C/Stufe 1 schmelzen", [], null, [named("Butter")])).toBe(
      "Butter (200 g) [time 3 Min.] [temp 100 °C] [speed Stufe 1] schmelzen",
    );
    expect(shown("3 Min./Modus „Teig kneten“", [], null, [named("Teig")])).toBe("[time 3 Min.] [dough Teig kneten]");
  });
});
