// KH: tests for the recipe page's two-column ingredient line: amount and unit left, food and note right, an empty
// left cell for a line without an amount, and the plain inline flow when columns are not asked for. Also the rows
// wrapper (.kh-ingredient-rows) and section heading of the whole ingredient list.
import { mount } from "@vue/test-utils";
import { describe, expect, test, vi } from "vitest";
import RecipeIngredientListItem from "~/components/Domain/Recipe/RecipeIngredientListItem.vue";
import RecipeIngredients from "~/components/Domain/Recipe/RecipeIngredients.vue";

const parsed = vi.hoisted(() => ({
  value: { quantity: "200", unit: "g", name: "Mehl", note: "" } as Record<string, string | undefined>,
}));
vi.mock("~/composables/recipes", () => ({
  useIngredientTextParser: () => ({ useParsedIngredientText: () => parsed.value, parseIngredientText: () => "" }),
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

// Vuetify pieces are stubbed to plain elements that still render their slots
const passthrough = { template: "<div><slot name=\"prepend\" /><slot /></div>" };

function mountList(value: object[], firstTitle = "") {
  return mount(RecipeIngredients, {
    props: { value: value as never, firstTitle },
    global: {
      stubs: {
        VListItem: passthrough,
        VListItemTitle: passthrough,
        VCheckbox: true,
        VDivider: true,
        AppButtonCopy: true,
        RecipeIngredientListItem: true,
      },
    },
  });
}

describe("ingredient list layout", () => {
  test("rows sit inside .kh-ingredient-rows and the section heading shows", () => {
    const wrapper = mountList([{ title: "Für den Teig", quantity: 200, note: "Mehl" }, { title: "", quantity: 0, note: "Salz" }]);
    const rows = wrapper.find(".kh-ingredient-rows");
    expect(rows.findAll(".ingredient-list-item")).toHaveLength(2);
    expect(wrapper.find(".kh-ingredient-title").text()).toBe("Für den Teig");
    expect(wrapper.findAll(".kh-ingredient-title")).toHaveLength(1);
  });

  test("an untitled first group is named after the recipe once a later group has a title", () => {
    const lines = [{ title: "", note: "Kartoffeln" }, { title: "Für die Soße", note: "Sahne" }];
    const titles = (wrapper: ReturnType<typeof mountList>) => wrapper.findAll(".kh-ingredient-title").map(t => t.text());
    expect(titles(mountList(lines, "Ofenkartoffeln"))).toEqual(["Ofenkartoffeln", "Für die Soße"]);
    expect(titles(mountList(lines))).toEqual(["Für die Soße"]); // without a name (cook steps) no extra heading
    expect(titles(mountList([{ title: "", note: "Salz" }], "Ofenkartoffeln"))).toEqual([]); // no sections, no heading
  });
});
