// KH: tests for the recipe editor opened from a draft: the bar under it (only with ?khDraft; back leaves the editor,
// which reverts the draft, save is the editor's save) and the start at the steps for the no-steps banner.
import { readFileSync } from "node:fs";
import { mount } from "@vue/test-utils";
import { createI18n } from "vue-i18n";
import { beforeEach, describe, expect, test, vi } from "vitest";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import KhDraftEditBar from "../components/KhDraftEditBar.vue";
import { focusSteps, withoutEmptySteps } from "../composables/use-kh-editor-focus";
import de from "../../lang/de-DE.json";
import en from "../../lang/en-US.json";

const DRAFT = "0b6e7c1a-2f3d-4e5f-8a9b-0c1d2e3f4a5b";
let query: Record<string, string> = {};

beforeEach(() => {
  query = {};
  vi.stubGlobal("useRoute", () => ({ query }));
});

function bar() {
  return mount(KhDraftEditBar, {
    global: {
      plugins: [createVuetify({ components }), createI18n({ legacy: false, locale: "de", messages: { de, en } })],
      mocks: { $globals: { icons: { arrowLeftBold: "", save: "" } } },
    },
  });
}

describe("KhDraftEditBar", () => {
  test("only under an editor opened from a draft", () => {
    expect(bar().text()).toBe("");
    query = { edit: "true", khDraft: DRAFT };
    expect(bar().text()).toContain("Zurück zur Prüfung");
    expect(bar().text()).toContain("Speichern und fertig");
  });

  test("back and save tell the page, which leaves the editor (revert) or saves", async () => {
    query = { edit: "true", khDraft: DRAFT };
    const wrapper = bar();
    const [back, save] = wrapper.findAll("button");
    await back!.trigger("click");
    await save!.trigger("click");
    expect(wrapper.emitted("back")).toHaveLength(1);
    expect(wrapper.emitted("save")).toHaveLength(1);
    const page = readFileSync("app/components/Domain/Recipe/RecipePage/RecipePage.vue", "utf8");
    expect(page).toContain("<KhDraftEditBar v-if=\"isEditMode\" @back=\"closeEditor\" @save=\"saveRecipe\" />");
  });
});

describe("focusSteps", () => {
  /** The steps' area with a text field, scroll and focus watched. */
  function area() {
    const element = document.createElement("form");
    const field = document.createElement("textarea");
    element.append(field);
    document.body.append(element);
    element.scrollIntoView = vi.fn();
    return { element, field };
  }

  test("without steps it adds one and puts the cursor in it", async () => {
    const { element, field } = area();
    const addStep = vi.fn();
    await focusSteps(() => element, 0, addStep);
    expect(addStep).toHaveBeenCalledTimes(1);
    expect(element.scrollIntoView).toHaveBeenCalled();
    expect(document.activeElement).toBe(field);
  });

  test("with steps it only scrolls there", async () => {
    const { element, field } = area();
    const addStep = vi.fn();
    await focusSteps(() => element, 2, addStep);
    expect(addStep).not.toHaveBeenCalled();
    expect(element.scrollIntoView).toHaveBeenCalled();
    expect(document.activeElement).not.toBe(field);
  });

  test("the added step is not saved when nothing was typed into it", () => {
    const text = { title: "", text: "Umrühren.", ingredientReferences: [] };
    const heading = { title: "Teig", text: "", ingredientReferences: [] };
    const linked = { title: "", text: "", ingredientReferences: [{ referenceId: DRAFT }] };
    expect(withoutEmptySteps([text, { title: "", text: " ", ingredientReferences: [] }, heading, linked])).toEqual([text, heading, linked]);
    const page = readFileSync("app/components/Domain/Recipe/RecipePage/RecipePage.vue", "utf8");
    expect(page).toContain("recipe.value.recipeInstructions = withoutEmptySteps(recipe.value.recipeInstructions);");
  });
});
