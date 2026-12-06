// KH: tests for the unit style (short, long; nothing chosen is short): the lib function and the hook in Mealie's ingredient text.
import { afterEach, describe, expect, test, vi } from "vitest";
import { asKhUnitStyle, khUnitName, khUnitStyle } from "../lib/unit-style";
import { useIngredientTextParser } from "~/composables/recipes/use-recipe-ingredients";
import { useLocales } from "~/composables/use-locales";

vi.mock("~/composables/use-locales");

const spoon = { name: "Esslöffel", pluralName: "Esslöffel", abbreviation: "EL", pluralAbbreviation: "EL", useAbbreviation: false };
const gram = { name: "Gramm", pluralName: "Gramm", abbreviation: "g", pluralAbbreviation: "", useAbbreviation: true };
const cup = { name: "Tasse", pluralName: "Tassen", abbreviation: "", pluralAbbreviation: "", useAbbreviation: true };

afterEach(() => {
  khUnitStyle.value = null;
});

describe("khUnitName", () => {
  test("nothing chosen shows the abbreviation, whatever the unit's own flag says", () => {
    expect(khUnitName(spoon, false)).toBe("EL");
    expect(khUnitName(gram, false)).toBe("g");
    expect(khUnitName({ name: "Milliliter", abbreviation: "ml", useAbbreviation: false }, false)).toBe("ml");
  });

  test("short uses the abbreviation, plural falls back to the singular one, no abbreviation falls back to the name", () => {
    khUnitStyle.value = "short";
    expect(khUnitName(spoon, true)).toBe("EL");
    expect(khUnitName(gram, true)).toBe("g");
    expect(khUnitName(cup, false)).toBe("Tasse");
    expect(khUnitName(cup, true)).toBe("Tassen");
  });

  test("long spells the name out even when the unit is stored as abbreviation", () => {
    khUnitStyle.value = "long";
    expect(khUnitName(gram, false)).toBe("Gramm");
    expect(khUnitName(cup, true)).toBe("Tassen");
  });

  test("asKhUnitStyle knows only the two styles", () => {
    expect(asKhUnitStyle("short")).toBe("short");
    expect(asKhUnitStyle("long")).toBe("long");
    expect(asKhUnitStyle("default")).toBeNull();
    expect(asKhUnitStyle(undefined)).toBeNull();
  });
});

describe("hook in the ingredient text", () => {
  const text = (unit: typeof spoon) => {
    vi.mocked(useLocales).mockReturnValue({ locales: [{ value: "de-DE" }], locale: { value: "de-DE" } } as never);
    return useIngredientTextParser().useParsedIngredientText({ quantity: 2, unit, food: { name: "Mehl" }, note: "" } as never, 1, false).unit;
  };

  test("follows the person's style, short when nothing is chosen", () => {
    expect(text(gram)).toBe("g");
    expect(text(spoon)).toBe("EL");
    khUnitStyle.value = "long";
    expect(text(gram)).toBe("Gramm");
    khUnitStyle.value = "short";
    expect(text(spoon)).toBe("EL");
  });
});
