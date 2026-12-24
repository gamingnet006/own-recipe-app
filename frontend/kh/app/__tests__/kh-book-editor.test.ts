// KH: the book editor's settings column (D43, D99): what reaches the pages, a page size the server does not take, and
// the recipes' QR codes (D115).
import { config, flushPromises, mount } from "@vue/test-utils";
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

const post = vi.fn();
vi.mock("~/composables/api/api-client", () => ({ useRequests: () => ({ post }) }));
vi.stubGlobal("useNuxtApp", () => ({ $globals: { icons: {} }, $khFeatures: { baseUrl: "https://kochheft.example/" } }));
config.global.plugins = []; // the editor's $t would reach the global test i18n first, which holds Mealie's texts only

const recipe = { id: "r1", slug: "brot", name: "Brot", recipeServings: 4, recipeCategory: [] } as never;
const print = { name: "KhPrintBook", props: ["settings", "oven", "codes"], template: "<div />" };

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

describe("the recipes' QR codes", () => {
  const CODE = "https://kochheft.example/api/kh/print/r/t1";
  const shareLinks = (on: boolean) => setKhAddons({ flags: DEFAULT_ADDONS, enabled: { ...DEFAULT_ADDONS, shareLinks: on }, unavailable: [] });
  const pdfButton = (wrapper: ReturnType<typeof editor>["wrapper"]) => wrapper.findAll("button").find(button => button.text() === "Als PDF herunterladen")!;

  beforeEach(() => {
    shareLinks(false);
    post.mockReset().mockResolvedValue({ data: { brot: "t1" }, error: null });
  });

  test("the links are asked for once the switch is on, and only once", async () => {
    const { settings, pages } = editor();
    await flushPromises();
    expect(post).not.toHaveBeenCalled();
    expect(pages().codes).toEqual({});
    settings.qr = true;
    await flushPromises();
    expect(post).toHaveBeenCalledExactlyOnceWith("/api/kh/print/links", { slugs: ["brot"] });
    expect(pages().codes).toEqual({ brot: CODE });
    settings.qr = false;
    await flushPromises();
    expect(pages().codes).toEqual({});
    settings.qr = true;
    await flushPromises();
    expect(pages().codes).toEqual({ brot: CODE });
    expect(post).toHaveBeenCalledOnce();
  });

  test("nothing prints before the codes are there", async () => {
    let answer = (_: unknown) => {};
    post.mockReturnValue(new Promise(resolve => (answer = resolve)));
    const { wrapper } = editor({ qr: true });
    await flushPromises();
    expect(pdfButton(wrapper).attributes("disabled")).toBeDefined();
    answer({ data: { brot: "t1" }, error: null });
    await flushPromises();
    expect(pdfButton(wrapper).attributes("disabled")).toBeUndefined();
  });

  test("a recipe that comes into the book meanwhile gets its code too before anything prints", async () => {
    const answers: ((_: unknown) => void)[] = [];
    post.mockImplementation(() => new Promise(resolve => answers.push(resolve)));
    const { wrapper, pages } = editor({ qr: true });
    await flushPromises();
    await wrapper.setProps({ recipes: [recipe, { id: "r2", slug: "suppe", name: "Suppe", recipeServings: 4, recipeCategory: [] } as never] });
    await flushPromises();
    expect(post).toHaveBeenCalledOnce(); // asked for one after the other, so no recipe gets two links
    answers[0]!({ data: { brot: "t1" }, error: null });
    await flushPromises();
    expect(post).toHaveBeenLastCalledWith("/api/kh/print/links", { slugs: ["suppe"] });
    expect(pdfButton(wrapper).attributes("disabled")).toBeDefined();
    answers[1]!({ data: {}, error: null }); // deleted by now: the server leaves it out and nobody asks again
    await flushPromises();
    expect(post).toHaveBeenCalledTimes(2);
    expect(pages().codes).toEqual({ brot: CODE });
    expect(pdfButton(wrapper).attributes("disabled")).toBeUndefined();
  });

  test("a recipe whose code cannot be loaded no longer stops the print once it is out of the book", async () => {
    const { wrapper } = editor({ qr: true });
    await flushPromises();
    post.mockResolvedValueOnce({ data: null, error: new Error("offline") });
    await wrapper.setProps({ recipes: [recipe, { id: "r2", slug: "suppe", name: "Suppe", recipeServings: 4, recipeCategory: [] } as never] });
    await flushPromises();
    expect(pdfButton(wrapper).attributes("disabled")).toBeDefined();
    await wrapper.setProps({ recipes: [recipe] });
    await flushPromises();
    expect(wrapper.text()).not.toContain("Die QR-Codes ließen sich nicht laden.");
    expect(pdfButton(wrapper).attributes("disabled")).toBeUndefined();
  });

  test("a failed request is said and can be tried again", async () => {
    post.mockResolvedValueOnce({ data: null, error: new Error("offline") });
    const { settings, wrapper, pages } = editor({ qr: true });
    await flushPromises();
    expect(wrapper.text()).toContain("Die QR-Codes ließen sich nicht laden.");
    expect(pdfButton(wrapper).attributes("disabled")).toBeDefined(); // a book would come out without them
    settings.qr = false;
    await flushPromises();
    expect(pdfButton(wrapper).attributes("disabled")).toBeUndefined();
    post.mockResolvedValueOnce({ data: null, error: new Error("offline") });
    settings.qr = true;
    await flushPromises();
    await wrapper.findAll("button").find(button => button.text() === "Erneut versuchen")!.trigger("click");
    await flushPromises();
    expect(wrapper.text()).not.toContain("Die QR-Codes ließen sich nicht laden.");
    expect(pages().codes).toEqual({ brot: CODE });
  });

  test("the hint says what a scan opens and where the codes lead", async () => {
    expect(editor().wrapper.text()).not.toContain("https://kochheft.example");
    const locked = editor({ qr: true }).wrapper.text();
    expect(locked).toContain("mit Anmeldung");
    expect(locked).toContain("https://kochheft.example");
    shareLinks(true);
    expect(editor({ qr: true }).wrapper.text()).toContain("öffnet den neuesten Stand des Rezepts, ohne Anmeldung");
  });
});
