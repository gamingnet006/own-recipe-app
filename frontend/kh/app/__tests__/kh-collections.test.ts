// KH: tests for the collections list: the rows and their order, the target of "Collections" in the menus and the ⋮ menu
// entries that only people who organize get.
import { describe, expect, test } from "vitest";
import { barTargets, moreSections, sidebarTargets } from "../composables/use-kh-navigation";
import { collectionMenu, collectionRows } from "../lib/collections";
import khTexts from "../../lang/en-US.json";
import khTextsDe from "../../lang/de-DE.json";

const book = (id: string, position: number, householdId = "h1") =>
  ({ id, name: `Book ${id}`, slug: `book-${id}`, position, householdId });

describe("collectionRows", () => {
  test("ordered by position, each leading to Mealie's page of that collection", () => {
    const rows = collectionRows([book("b", 1), book("a", 0)], "familie", "h1", false);
    expect(rows).toEqual([
      { id: "a", name: "Book a", to: "/g/familie/cookbooks/book-a" },
      { id: "b", name: "Book b", to: "/g/familie/cookbooks/book-b" },
    ]);
  });
  test("other households' collections are hidden only when the person chose so", () => {
    const all = [book("a", 0), book("x", 1, "h2")];
    expect(collectionRows(all, "familie", "h1", false).map(row => row.id)).toEqual(["a", "x"]);
    expect(collectionRows(all, "familie", "h1", true).map(row => row.id)).toEqual(["a"]);
  });
  test("no collections, no rows", () => {
    expect(collectionRows([], "familie", "h1", false)).toEqual([]);
  });
});

describe("collectionMenu", () => {
  test("the list offers to manage, a collection's page to edit and delete", () => {
    expect(collectionMenu("list", true).map(entry => entry.event)).toEqual(["manage"]);
    expect(collectionMenu("page", true).map(entry => entry.event)).toEqual(["edit", "delete"]);
  });
  test("without the permission there is no entry", () => {
    expect(collectionMenu("list", false)).toEqual([]);
    expect(collectionMenu("page", false)).toEqual([]);
  });
});

describe("navigation", () => {
  test("Collections in the side menu and under More opens the list, not the management page", () => {
    const side = sidebarTargets("familie").find(target => target.key === "cookbooks");
    const more = moreSections("familie", "u1").plan.find(target => target.key === "cookbooks");
    expect(side?.to).toBe("/g/familie/sammlungen");
    expect(more?.to).toBe("/g/familie/sammlungen");
    expect(barTargets("familie").some(target => target.key === "cookbooks")).toBe(false);
  });
});

describe("texts", () => {
  test("the new texts exist in German and English", () => {
    for (const key of ["manage", "new", "empty"] as const) {
      expect(khTexts.kh.collections[key], key).toBeTruthy();
      expect(khTextsDe.kh.collections[key], key).toBeTruthy();
    }
  });
});
