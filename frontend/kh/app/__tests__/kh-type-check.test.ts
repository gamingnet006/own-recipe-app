// KH: tests for the rules of the type check in the CI (kh/type-check.mjs): ours stay clean, Mealie's known errors pass,
// and a message without a file (a broken configuration) never does.
import { describe, expect, test } from "vitest";
import { countKnown, errorsByFile, reports } from "../../type-check.mjs";

const OUTPUT = `app/a.vue(1,2): error TS2532: Object is possibly 'undefined'.
  Type 'undefined' is not assignable to type 'string'.
app/a.vue(9,2): error TS2345: Argument of type 'null'.
kh/app/b.ts(3,4): error TS2339: Property 'auto' does not exist.
error TS5083: Cannot read file 'tsconfig.json'.
`;

describe("the type check", () => {
  test("counts the errors by file; the lines that explain one do not count", () => {
    expect(Object.entries(errorsByFile(OUTPUT)).map(([file, lines]) => [file, lines.length])).toEqual([["app/a.vue", 2], ["kh/app/b.ts", 1], ["", 1]]);
  });
  test("known errors are only Mealie's", () => {
    expect(countKnown(errorsByFile(OUTPUT))).toEqual({ "app/a.vue": 2 });
  });
  test("fails for ours, for one without a file and for a file of Mealie's with another number", () => {
    const failing = (known: Record<string, number>) => reports(errorsByFile(OUTPUT), known).map(text => text.split(":")[0]);
    expect(failing({ "app/a.vue": 2 })).toEqual(["kh/app/b.ts", "(no file)"]);
    expect(failing({ "app/a.vue": 1, "app/c.ts": 1 })).toEqual(["app/a.vue", "kh/app/b.ts", "(no file)", "app/c.ts"]);
    expect(reports({}, {})).toEqual([]);
  });
});
