// KH: the draft preview's lines: saving one line never closes another one that was opened meanwhile.
import { config, flushPromises, mount } from "@vue/test-utils";
import { createI18n } from "vue-i18n";
import { describe, expect, test, vi } from "vitest";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import KhDraftReview from "../components/KhDraftReview.vue";
import KhEditableLine from "../components/KhEditableLine.vue";
import { makeRecipe } from "~/tests/factories";
import de from "../../lang/de-DE.json";

vi.mock("~/composables/api", () => ({ useStaticRoutes: () => ({ recipeImage: () => "" }) }));

config.global.plugins = []; // the lines' $t would reach the global test i18n first, which holds Mealie's texts only

const recipe = makeRecipe({
  name: "Kuchen",
  recipeIngredient: [{ originalText: "200 g Mehl", display: "200 g Mehl" }] as never,
  recipeInstructions: [{ text: "Rühren." }] as never,
});

function setup(edit: () => Promise<boolean>) {
  vi.stubGlobal("ResizeObserver", class { observe() {} unobserve() {} disconnect() {} }); // the growing text field
  return mount(KhDraftReview, {
    props: { recipe, editable: true, edit },
    global: {
      plugins: [createVuetify({ components }), createI18n({ legacy: false, locale: "de", messages: { de }, missingWarn: false, fallbackWarn: false })],
      mocks: { $globals: { icons: { edit: "edit" } } },
      components: { KhEditableLine },
      stubs: { RecipeIngredientHtml: true, RecipeYield: true, SafeMarkdown: true },
    },
  });
}

const pencil = `button[aria-label="${de.kh.drafts.edit.pencil}"]`;
const field = "input, textarea:not([readonly])";

describe("KhDraftReview", () => {
  test("a line opened while another one is still being saved stays open with what was typed", async () => {
    let saved = (_: boolean) => {};
    const wrapper = setup(() => new Promise((resolve) => { saved = resolve; }));
    await wrapper.findAll(pencil)[0]!.trigger("click");
    await wrapper.find(field).setValue("Omas Kuchen");
    await wrapper.find(field).trigger("blur"); // tapping the ingredient leaves the title, which saves it
    await wrapper.findAll(pencil).at(-1)!.trigger("click"); // the step
    await flushPromises();
    await wrapper.findAll(field).at(-1)!.setValue("Rühren und backen.");
    saved(true);
    await flushPromises();
    expect(wrapper.findAll(field).map(open => (open.element as HTMLTextAreaElement).value)).toContain("Rühren und backen.");
  });

  test("a saved line closes, a failed one stays open", async () => {
    let answer = false;
    const wrapper = setup(async () => answer);
    await wrapper.findAll(pencil)[0]!.trigger("click");
    await wrapper.find(field).setValue("Omas Kuchen");
    await wrapper.find(field).trigger("blur");
    await flushPromises();
    expect(wrapper.find(field).exists()).toBe(true);
    answer = true;
    await wrapper.find(field).trigger("blur");
    await flushPromises();
    expect(wrapper.find(field).exists()).toBe(false);
  });
});
