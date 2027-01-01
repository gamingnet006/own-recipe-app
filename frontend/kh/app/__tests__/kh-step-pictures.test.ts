// KH: tests for the pictures of a step (D120): they leave the text for the text field and come back behind it, show
// above or below the words as this device wants, never mix with amounts and times, and take their file along.
import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, test, vi } from "vitest";
import {
  joinPictures, keptAssets, mergedText, picturePlace, splitPictures, STEP_PHOTO, withPictures, withoutPictures,
} from "../lib/step-pictures";
import { khStepPrint, stepDisplay, type KhStepIngredient } from "../lib/step-text";
import { mergeSteps } from "~/lib/recipe/instruction-merge";
import SafeMarkdown from "~/components/global/SafeMarkdown.vue";
import type { RecipeOut } from "~/lib/api/types/recipe";

vi.mock("~/composables/use-global-i18n", () => ({ useGlobalI18n: () => ({ locale: { value: "de-DE" }, t: (key: string) => key }) }));

const PHOTO = "<img src=\"/api/media/recipes/r1/assets/butter.jpg\" height=\"100%\" width=\"100%\"/>";
const DRAWING = "<img src=\"/kh-steps/fold-in.svg\" alt=\"Unterheben\" title=\"Von unten nach oben, 10 Minuten lang.\"/>";

vi.stubGlobal("useNuxtApp", () => ({}));

afterEach(() => {
  picturePlace.value = "below";
});

describe("the text field gets the words only", () => {
  test.each([
    ["a picture as Mealie appends it", `Butter schmelzen.${PHOTO}`, "Butter schmelzen.", [PHOTO]],
    ["behind a blank line, as Kochheft writes it", `Butter schmelzen.\n\n${PHOTO}`, "Butter schmelzen.", [PHOTO]],
    ["several", `Rühren.\n\n${PHOTO}\n\n${DRAWING}`, "Rühren.", [PHOTO, DRAWING]],
    ["in front of the words", `${PHOTO}\n\nRühren.`, "Rühren.", [PHOTO]],
    ["a picture alone", PHOTO, "", [PHOTO]],
    ["no picture", "Rühren.\n", "Rühren.\n", []],
    ["a picture in the middle of the words stays there", `Erst so ${PHOTO} dann so.`, `Erst so ${PHOTO} dann so.`, []],
  ])("%s", (_name, text, words, pictures) => {
    expect(splitPictures(text)).toEqual({ words, pictures });
  });
  test("what is typed comes back unchanged, line breaks at the end too", () => {
    for (const words of ["Rühren.", "Rühren. ", "Rühren.\n", "Rühren.\n\n", "Rühren.\n\n\n", "", " ", "\n"]) {
      for (const pictures of [[], [PHOTO], [DRAWING, PHOTO]]) {
        expect(splitPictures(joinPictures(words, pictures))).toEqual({ words, pictures });
      }
    }
  });
  test("two steps made one keep both pictures behind the words", () => {
    expect(mergedText(`Rühren.\n\n${PHOTO}`, `Backen.\n\n${DRAWING}`)).toBe(`Rühren. Backen.\n\n${PHOTO}\n\n${DRAWING}`);
    expect(mergedText("Rühren.", "Backen.")).toBe("Rühren. Backen.");
    const steps = [{ text: `Rühren.${PHOTO}` }, { text: "Backen." }];
    mergeSteps(steps, 0, 1);
    expect(steps).toEqual([expect.objectContaining({ text: `Rühren. Backen.\n\n${PHOTO}` })]);
    expect(mergedText(`Rühren.\n\n${DRAWING}`, `Backen.\n\n${DRAWING}`)).toBe(`Rühren. Backen.\n\n${DRAWING}`);
  });
  test("a text for a message has no picture in it", () => {
    expect(withoutPictures(`Rühren.\n\n${DRAWING}`).trim()).toBe("Rühren.");
    expect(withoutPictures(`Erst ![Teig](/a.jpg) dann ${PHOTO} so.`)).toBe("Erst  dann  so.");
  });
});

describe("where the pictures stand", () => {
  test("below the words unless this device wants them above", () => {
    expect(withPictures("Rühren.", [PHOTO])).toBe(`Rühren.\n\n<div class="kh-pictures">${PHOTO}</div>`);
    picturePlace.value = "above";
    expect(withPictures("Rühren.", [PHOTO])).toBe(`<div class="kh-pictures">${PHOTO}</div>\n\nRühren.`);
  });
  test("a drawing comes with its name and its tip", () => {
    expect(withPictures("Rühren.", [DRAWING])).toContain(
      `<div class="kh-drawing">${DRAWING}<b>Unterheben</b><span>Von unten nach oben, 10 Minuten lang.</span></div>`,
    );
  });
  test("nothing around a step without pictures", () => {
    expect(withPictures("Rühren.", [])).toBe("Rühren.");
  });
  test("the page keeps the frame, and the words are still read as markdown", () => {
    for (const place of ["above", "below"] as const) {
      picturePlace.value = place;
      const step = mount(SafeMarkdown, { props: { source: withPictures("**Rühren**", [DRAWING, PHOTO]) } });
      expect(step.get("p strong").text()).toBe("Rühren");
      expect(step.get(".kh-pictures > .kh-drawing > b").text()).toBe("Unterheben");
      expect(step.findAll(".kh-pictures img")).toHaveLength(2);
      expect(step.element.firstElementChild?.className).toBe(place === "above" ? "kh-pictures" : "");
    }
  });
});

describe("the step as the views show it", () => {
  const butter: KhStepIngredient = { referenceId: "b", names: ["Butter"], amount: "200 g" };
  const steps = (text: string) => [{ text, ingredientReferences: [{ referenceId: "b" }] }];

  test("amounts and times go into the words, never into a picture", () => {
    const text = `Butter 5 Minuten rühren.\n\n${DRAWING}\n\n${PHOTO}`;
    const { html, times } = stepDisplay(0, text, [butter], steps(text), new Set());
    expect(html.startsWith("Butter <span class=\"kh-amount\">(200 g)</span> <span class=\"kh-time\">5 Minuten</span> rühren.\n\n")).toBe(true);
    expect(html).toContain(`<div class="kh-pictures"><div class="kh-drawing">${DRAWING}`);
    expect(times).toHaveLength(1);
  });
  test("the name of a drawing is no share of an ingredient", () => {
    const egg: KhStepIngredient = { referenceId: "b", names: ["Ei", "Eier"], amount: "4", shareAmount: part => String(4 * part) };
    const texts = ["Alles trennen.\n\n<img src=\"/kh-steps/separate-eggs.svg\" alt=\"Die Hälfte der Eier\" title=\"\"/>", "Den Rest der Eier unterheben."];
    const both = texts.map(text => ({ text, ingredientReferences: [{ referenceId: "b" }] }));
    expect(stepDisplay(1, texts[1]!, [egg], both, new Set()).html).toBe(texts[1]);
  });
  test("Mealie's own print view has the pictures too", () => {
    const step = { text: `Rühren.\n\n${DRAWING}` };
    const html = khStepPrint(0, step as never, { recipeInstructions: [step], recipeIngredient: [] } as unknown as RecipeOut, 1);
    expect(html).toContain("<div class=\"kh-drawing\">");
  });
});

const file = (fileName: string, icon = STEP_PHOTO) => ({ name: fileName, icon, fileName });

describe("the file of a photo taken off a step", () => {
  const recipe = (texts: string[], notes: string[] = []) => ({
    assets: [file("butter.jpg"), file("rechnung.pdf")],
    recipeInstructions: texts.map(text => ({ text })),
    notes: notes.map(text => ({ title: "", text })),
  }) as unknown as RecipeOut;

  test("goes with it, and nothing else does", () => {
    expect(keptAssets(recipe(["Rühren."]), `Rühren.${PHOTO}`)).toEqual([file("rechnung.pdf")]);
  });
  test("stays while another step or a note shows it", () => {
    expect(keptAssets(recipe(["Rühren.", PHOTO]), `Rühren.${PHOTO}`)).toHaveLength(2);
    expect(keptAssets(recipe(["Rühren."], [PHOTO]), `Rühren.${PHOTO}`)).toHaveLength(2);
  });
  test("stays when the step never showed it", () => {
    expect(keptAssets(recipe(["Rühren."]), "Rühren.")).toHaveLength(2);
  });
  test("stays when somebody had attached it to the recipe and only showed it at the step", () => {
    const attached = { ...recipe(["Rühren."]), assets: [file("butter.jpg", "mdi-file-image")] };
    expect(keptAssets(attached, `Rühren.${PHOTO}`)).toHaveLength(1);
  });
});
