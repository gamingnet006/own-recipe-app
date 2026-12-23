// KH: the book editor's settings column (D43, D99): what reaches the pages, and a page size the server does not take.
import { config, mount } from "@vue/test-utils";
import { createI18n } from "vue-i18n";
import { beforeEach, describe, expect, test, vi } from "vitest";
import { reactive } from "vue";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import KhBookEditor from "../components/KhBookEditor.vue";
import { setKhAddons } from "../composables/use-kh-addons";
import { DEFAULT_ADDONS } from "../lib/addons";
import { defaultBookSettings } from "../lib/book";
import { useKhOven } from "../lib/oven";
import de from "../../lang/de-DE.json";

vi.mock("~/composables/api/api-client", () => ({ useRequests: () => ({}) }));
vi.stubGlobal("useNuxtApp", () => ({ $globals: { icons: {} } }));
config.global.plugins = []; // the editor's $t would reach the global test i18n first, which holds Mealie's texts only

const recipe = { id: "r1", slug: "brot", name: "Brot", recipeServings: 4, recipeCategory: [] } as never;
const print = { name: "KhPrintBook", props: ["settings", "oven"], template: "<div />" };

/** The editor of a book with one recipe; SETTINGS is the page's object, as v-model:settings changes it. */
function editor(over = {}) {
  const settings = reactive({ ...defaultBookSettings("Kuchen", "Muster", 2026), ...over });
  const wrapper = mount(KhBookEditor, {
    props: { mode: "book", recipes: [recipe], canSave: false, settings, flags: {} },
    global: {
      plugins: [createVuetify({ components }), createI18n({ legacy: false, locale: "de", messages: { de }, missingWarn: false, fallbackWarn: false })],
      stubs: { KhPrintBook: print, KhBookChapters: true, KhBookImageField: true, KhBookRecipeRow: true, VTextarea: { template: "<textarea />" } },
    },
  });
  return { settings, wrapper, pages: () => wrapper.findComponent(print).props() };
}

describe("the fan-oven bracket", () => {
  beforeEach(() => setKhAddons({ flags: DEFAULT_ADDONS, enabled: { ...DEFAULT_ADDONS, oven: true }, unavailable: [] }));

  test("the pages get this device's oven, unless the switch or the add-on is off", async () => {
    useKhOven().value = "fan";
    expect(editor().pages().oven).toBe("fan");
    expect(editor({ oven: false }).pages().oven).toBeNull();
    setKhAddons({ flags: DEFAULT_ADDONS, enabled: { ...DEFAULT_ADDONS, oven: false }, unavailable: [] });
    expect(editor().pages().oven).toBeNull();
  });
});

describe("an own page size", () => {
  test("a size the server does not take is explained and stays out of the settings", async () => {
    const { settings, wrapper } = editor({ format: "custom" });
    const width = wrapper.findAll("input[type=number]")[0]!;
    await width.setValue("50");
    expect(wrapper.text()).toContain("Zwischen 80 und 420 mm");
    expect(settings.widthMm).toBe(170);
    await width.setValue("");
    expect(settings.widthMm).toBe(170);
    await width.setValue("150");
    expect(settings.widthMm).toBe(150);
    expect(wrapper.text()).not.toContain("Zwischen 80 und 420 mm");
  });
});
