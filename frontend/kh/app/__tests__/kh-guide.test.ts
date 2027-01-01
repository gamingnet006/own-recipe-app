// KH: tests for the short guide (D109): its sections, the ones an add-on switch leaves out, its address, and that every
// section has its texts in both languages with the same number of lines.
import { describe, expect, test } from "vitest";
import { DEFAULT_ADDONS } from "../lib/addons";
import { GUIDE_SECTIONS, guidePath, guideSections } from "../lib/guide";
import khTexts from "../../lang/en-US.json";
import khTextsDe from "../../lang/de-DE.json";

describe("guideSections", () => {
  test("has the nine sections in order", () => {
    expect(guideSections(DEFAULT_ADDONS).map(section => section.key)).toEqual(
      ["add", "find", "cook", "shopping", "week", "cookbooks", "share", "settings", "help"],
    );
  });

  test("leaves out shopping, week and cookbooks while their add-ons are off", () => {
    const off = { ...DEFAULT_ADDONS, shopping: false, planner: false, books: false };
    expect(guideSections(off).map(section => section.key)).toEqual(["add", "find", "cook", "share", "settings", "help"]);
  });
});

test("the guide lives on a page of the group", () => {
  expect(guidePath("home")).toBe("/g/home/anleitung");
});

test("every section has a title and lines in both languages, the same number in each", () => {
  const de = khTextsDe.kh.guide.sections as Record<string, { title: string; text: string }>;
  const en = khTexts.kh.guide.sections as Record<string, { title: string; text: string }>;
  for (const { key } of GUIDE_SECTIONS) {
    for (const texts of [de, en]) {
      expect(texts[key]?.title, key).toBeTruthy();
      expect(texts[key]?.text, key).toBeTruthy();
    }
    expect(de[key]!.text.split("\n").length, key).toBe(en[key]!.text.split("\n").length);
  }
});
