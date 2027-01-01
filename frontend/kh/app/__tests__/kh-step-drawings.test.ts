// KH: tests for the small collection of drawings (D120): each has its file, name and tip in both languages, a step's own
// words suggest the fitting ones, and the tag put into a step is one the views know as a drawing.
import { readdirSync, readFileSync } from "node:fs";
import { describe, expect, test } from "vitest";
import { DRAWINGS, drawingSource, drawingTag, suggestedDrawings } from "../lib/step-drawings";
import { isDrawing, pictureAttribute } from "../lib/step-pictures";
import de from "../../lang/de-DE.json";
import en from "../../lang/en-US.json";

const keys = DRAWINGS.map(drawing => drawing.key);

test("every drawing has a file and every file is a drawing of the list", () => {
  const files = readdirSync("kh/public/kh-steps").map(name => name.replace(/\.svg$/, ""));
  expect([...keys].sort()).toEqual(files.sort());
});

test("the files are plain drawings: a white ground, no script, nothing from outside", () => {
  for (const key of keys) {
    const svg = readFileSync(`kh/public/kh-steps/${key}.svg`, "utf8");
    expect(svg).toContain("<path d=\"M0 0h120v90H0z\" fill=\"#fff\" stroke=\"none\"/>");
    expect(svg.replace("http://www.w3.org/2000/svg", "")).not.toMatch(/<script|<image|<use|href|http|\son\w+=/i);
  }
});

describe.each([["de-DE", de], ["en-US", en]])("names and tips in %s", (_locale, messages) => {
  const texts = messages.kh["step-pictures"].drawings as Record<string, { name: string; tip: string }>;
  test("each drawing has both, and no text belongs to none", () => {
    expect(Object.keys(texts).sort()).toEqual([...keys].sort());
  });
  test("they fit into the tag", () => {
    for (const { name, tip } of Object.values(texts)) {
      expect(name).toMatch(/^[^"<>&]+$/);
      expect(tip).toMatch(/^[^"<>&]+\.$/);
    }
  });
});

describe("what a step's words suggest", () => {
  test.each([
    ["Den Eischnee vorsichtig unterheben.", ["fold-in"]],
    ["Gently fold in the flour.", ["fold-in"]],
    ["Die Schokolade über dem Wasserbad schmelzen.", ["water-bath"]],
    ["45 Minuten backen und die Stäbchenprobe machen.", ["toothpick-test"]],
    ["Die Zwiebeln schälen und fein würfeln.", ["dice-onion"]],
    ["Finely chop the onion.", ["dice-onion"]],
    ["Die Eier trennen.", ["separate-eggs"]],
    ["Separate the eggs.", ["separate-eggs"]],
    ["Sahne steif schlagen.", ["stiff-peaks"]],
    ["Alles zu einem glatten Teig verkneten.", ["knead"]],
    ["Zugedeckt 1 Stunde gehen lassen.", ["let-rise"]],
    ["Den Teig dünn ausrollen.", ["roll-out"]],
    ["Roll out the dough.", ["roll-out"]],
    ["Von der langen Seite her aufrollen.", ["roll-up"]],
    ["Aus drei Strängen einen Zopf flechten.", ["braid"]],
    ["Die Springform einfetten.", ["grease-tin"]],
    ["In eine gefettete Form geben.", ["grease-tin"]],
    ["Den Teig in die Muffinförmchen füllen.", ["fill-cups"]],
    ["Die Creme mit dem Spritzbeutel auftragen.", ["piping-bag"]],
    ["Mehl und Backpulver darüber sieben.", ["sift"]],
    ["Die Nudeln abgießen.", ["drain"]],
    ["Das Fleisch scharf anbraten.", ["sear"]],
    ["Bei kleiner Hitze 20 Minuten köcheln lassen.", ["simmer"]],
    ["Die Suppe fein pürieren.", ["blend"]],
    ["Die Schnitzel panieren.", ["bread-coat"]],
    ["Nudelplatten und Soße abwechselnd schichten.", ["layer"]],
    ["Mit Eigelb bestreichen.", ["brush"]],
    ["Auf der mittleren Schiene 30 Minuten backen.", ["middle-rack"]],
    ["2 Stunden in den Kühlschrank stellen.", ["chill"]],
    ["Eier trennen, Eiweiß steif schlagen und unterheben.", ["fold-in", "separate-eggs", "stiff-peaks"]],
  ])("%s", (text, expected) => {
    expect(suggestedDrawings(text)).toEqual(expected);
  });
  test.each([
    "Die Zwiebeln glasig dünsten.",
    "Sieben Minuten kochen.",
    "Die Semmelbrösel untermischen und mit Paniermehl binden.",
    "Das Fleisch 10 Minuten ruhen lassen.",
    "Mit Salz und Pfeffer abschmecken.",
    "Bring the water to a boil.",
    "",
  ])("nothing for: %s", (text) => {
    expect(suggestedDrawings(text)).toEqual([]);
  });
  test("a picture already at the step suggests nothing", () => {
    expect(suggestedDrawings(`Rühren.\n\n${drawingTag("knead", "Teig kneten", "Mit den Handballen.")}`)).toEqual([]);
  });
});

test("the tag of a drawing carries its file, name and tip", () => {
  const tag = drawingTag("fold-in", "Unterheben", "Nicht rühren.");
  expect(isDrawing(tag)).toBe(true);
  expect(pictureAttribute(tag, "src")).toBe(drawingSource("fold-in"));
  expect([pictureAttribute(tag, "alt"), pictureAttribute(tag, "title")]).toEqual(["Unterheben", "Nicht rühren."]);
});
