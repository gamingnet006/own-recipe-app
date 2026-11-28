// KH: tests for the recipe page's two-column ingredient line: amount and unit left, food and note right, an empty
// left cell for a line without an amount, and the plain inline flow when columns are not asked for.
import { mount } from "@vue/test-utils";
import { describe, expect, test, vi } from "vitest";
import RecipeIngredientListItem from "~/components/Domain/Recipe/RecipeIngredientListItem.vue";

const parsed = vi.hoisted(() => ({
  value: { quantity: "200", unit: "g", name: "Mehl", note: "" } as Record<string, string | undefined>,
}));
vi.mock("~/composables/recipes", () => ({
  useIngredientTextParser: () => ({ useParsedIngredientText: () => parsed.value }),
}));
vi.stubGlobal("useRoute", () => ({ params: {} }));
vi.stubGlobal("useMealieAuth", () => ({ user: { value: undefined } }));

function mountLine(columns: boolean) {
  return mount(RecipeIngredientListItem, {
    props: { ingredient: {} as never, columns },
    global: { stubs: { SafeMarkdown: { props: ["source"], template: "<span>{{ source }}</span>" }, RecipeIngredientSubstitutions: true } },
  });
}

describe("two-column ingredient line", () => {
  test("amount and unit sit in the left cell, food in the right one", () => {
    const wrapper = mountLine(true);
    expect(wrapper.classes()).toContain("kh-columns");
    expect(wrapper.find(".kh-amount").text()).toMatch(/^200\s*g$/); // the real space is a ::after of the number
    expect(wrapper.find(".kh-what").text()).toBe("Mehl");
  });

  test("a line without an amount keeps an empty left cell", () => {
    parsed.value = { name: "Salz", note: "nach Geschmack" };
    const wrapper = mountLine(true);
    expect(wrapper.find(".kh-amount").text()).toBe("");
    expect(wrapper.find(".kh-what").text()).toContain("Salz");
    expect(wrapper.find(".kh-what").text()).toContain("nach Geschmack");
  });

  test("without the columns prop the line is no grid", () => {
    expect(mountLine(false).classes()).not.toContain("kh-columns");
  });
});
