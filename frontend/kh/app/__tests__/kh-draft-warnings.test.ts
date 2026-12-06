// KH: the hints on a draft: unused ingredients are one line with a count behind a toggle, and a hint about a line or the
// steps jumps there.
import { mount } from "@vue/test-utils";
import { createI18n } from "vue-i18n";
import { describe, expect, test, vi } from "vitest";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import KhDraftWarnings from "../components/KhDraftWarnings.vue";
import { groupWarnings, jumpTarget } from "../lib/draft-edit";
import de from "../../lang/de-DE.json";
import en from "../../lang/en-US.json";

vi.stubGlobal("useRoute", () => ({ params: { groupSlug: "familie" } }));

const warning = (kind: string, name = "") => ({ kind, name, recipeSlug: null, draftId: null });
const recipe = { recipeIngredient: [{ originalText: "200 g Mehl" }, { originalText: "2 Eier" }, { originalText: "1 Prise Salz" }] };
const unused = [warning("ingredient_unused", "Mehl"), warning("ingredient_unused", "Eier"), warning("ingredient_unused", "Salz")];

function show(props: object, locale: "de" | "en" = "de") {
  return mount(KhDraftWarnings, {
    props,
    global: {
      plugins: [createVuetify({ components }), createI18n({ legacy: false, locale, messages: { de, en } })],
      stubs: { NuxtLink: true },
    },
  });
}

describe("jump targets", () => {
  test("unused and unclear ingredients find their line by text", () => {
    expect(jumpTarget(recipe, warning("ingredient_unused", "Eier"))).toEqual({ kind: "ingredient", index: 1 });
    expect(jumpTarget(recipe, warning("amount_unusual", "1 Prise Salz"))).toEqual({ kind: "ingredient", index: 2 });
    expect(jumpTarget(recipe, warning("ingredient_unused", "Zucker"))).toBeNull();
  });

  test("times and temperatures lead to the steps; other hints go nowhere", () => {
    expect(jumpTarget(recipe, warning("time_unusual", "2 Tage"))).toEqual({ kind: "steps" });
    expect(jumpTarget(recipe, warning("temperature_unusual", "900 °C"))).toEqual({ kind: "steps" });
    expect(jumpTarget(recipe, warning("duplicate_link", "x"))).toBeNull();
  });

  test("groupWarnings splits off the unused ingredients", () => {
    const { unused: grouped, rest } = groupWarnings([...unused, warning("time_unusual", "x")]);
    expect(grouped).toHaveLength(3);
    expect(rest.map(w => w.kind)).toEqual(["time_unusual"]);
  });
});

describe("KhDraftWarnings", () => {
  test("three unused ingredients are one line with the count, the list hidden until toggled", async () => {
    const wrapper = show({ warnings: unused, recipe });
    expect(wrapper.text()).toContain("3 Zutaten kommen in keinem Schritt vor");
    expect(wrapper.findAll("li")).toHaveLength(0);
    await wrapper.find("button[aria-expanded]").trigger("click");
    expect(wrapper.findAll("li")).toHaveLength(3);
    expect(wrapper.text()).toContain("Verbergen");
  });

  test("one unused ingredient is singular, and English has its own text", () => {
    expect(show({ warnings: [unused[0]], recipe }).text()).toContain("1 Zutat kommt in keinem Schritt vor");
    expect(show({ warnings: unused, recipe }, "en").text()).toContain("3 ingredients are not used in any step");
  });

  test("a listed ingredient and a time hint jump", async () => {
    const wrapper = show({ warnings: [...unused, warning("time_unusual", "2 Tage")], recipe });
    await wrapper.find(".kh-warning-jump").trigger("click"); // the time hint
    await wrapper.find("button[aria-expanded]").trigger("click");
    await wrapper.findAll("li button")[1]!.trigger("click");
    expect(wrapper.emitted("jump")).toEqual([[{ kind: "steps" }], [{ kind: "ingredient", index: 1 }]]);
  });

  test("without a recipe nothing jumps", () => {
    expect(show({ warnings: [warning("time_unusual", "2 Tage")] }).find(".kh-warning-jump").exists()).toBe(false);
  });
});
