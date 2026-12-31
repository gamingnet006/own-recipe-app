// KH: what a draft was made from: its photos and its text next to each other, and photos added while it is reviewed (the
// one a shared note came without), chosen or pasted. The server and the clipboard are fakes.
import { config, flushPromises, mount } from "@vue/test-utils";
import { createI18n } from "vue-i18n";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import KhDraftOriginal from "../components/KhDraftOriginal.vue";
import KhDraftAddPhoto from "../components/KhDraftAddPhoto.vue";
import de from "../../lang/de-DE.json";

const toast = vi.hoisted(() => ({ info: vi.fn(), error: vi.fn() }));
const api = vi.hoisted(() => ({ addOriginals: vi.fn(), originalUrl: (id: string, n: number) => `/drafts/${id}/originals/${n}` }));
vi.mock("~/composables/use-toast", () => ({ alert: toast }));
vi.mock("../composables/use-kh-drafts", async original => ({ ...await original<object>(), useKhDraftsApi: () => api }));
config.global.plugins = []; // the component's $t would reach the global test i18n first, which holds Mealie's texts only

const read = vi.fn();
const global = {
  plugins: [createI18n({ legacy: false, locale: "de", messages: { de } })],
  mocks: { $globals: { icons: {} } },
  stubs: {
    VImg: { props: ["src"], template: "<img :src='src'>" },
    VBtn: { template: "<button><slot /></button>" },
    KhPhotoMove: true,
  },
};

/** The original of a ready text draft with FIELDS on top. */
function original(fields: object) {
  const draft = { id: "d1", status: "ready", sourceType: "text", sourceText: null, sourceUrl: null, originalFiles: [], ...fields };
  return mount(KhDraftOriginal, { props: { draft: draft as never }, global: { ...global, components: { KhDraftAddPhoto } } });
}

/** The button that says LABEL. */
const button = (wrapper: ReturnType<typeof original>, label: string) =>
  wrapper.findAll("button").find(item => item.text() === label);

describe("the original of a draft", () => {
  beforeEach(() => {
    Object.defineProperty(navigator, "clipboard", { value: { read }, configurable: true });
    [toast.info, toast.error, api.addOriginals, read].forEach(call => call.mockReset());
  });
  afterEach(() => vi.unstubAllGlobals());

  test("a text that has a photo shows both: the photo becomes the recipe photo", () => {
    const wrapper = original({ sourceText: "200 g Mehl", originalFiles: ["original-1.webp"] });
    expect(wrapper.find("img").attributes("src")).toBe("/drafts/d1/originals/1?v=original-1.webp");
    expect(wrapper.text()).toContain("200 g Mehl");
  });

  test("a note with photos shows its text below them", () => {
    const wrapper = original({ sourceType: "image", sourceText: "Omas Kuchen", originalFiles: ["original-1.webp", "original-2.webp"] });
    expect(wrapper.findAll("img")).toHaveLength(2);
    expect(wrapper.text()).toContain("Omas Kuchen");
  });

  test("a link stays a link, and only http(s) becomes clickable", () => {
    expect(original({ sourceType: "link", sourceUrl: "https://example.org/kuchen" }).find("a").attributes("href")).toBe("https://example.org/kuchen");
    const unsafe = original({ sourceType: "link", sourceUrl: "javascript:alert(1)" });
    expect(unsafe.find("a").exists()).toBe(false);
    expect(unsafe.text()).toContain("javascript:alert(1)");
  });

  test("a chosen photo is sent and the changed draft handed to the page", async () => {
    const changed = { id: "d1", originalFiles: ["original-1.webp"] };
    api.addOriginals.mockResolvedValue({ data: changed, error: null });
    const wrapper = original({ sourceText: "Text" });
    const input = wrapper.find("input[type='file']");
    const photo = new File(["x"], "dessert.jpg", { type: "image/jpeg" });
    Object.defineProperty(input.element, "files", { value: [photo] });
    await input.trigger("change");
    await flushPromises();
    expect(api.addOriginals).toHaveBeenCalledWith("d1", [photo]);
    expect(wrapper.emitted("changed")).toEqual([[changed]]);
  });

  test("a photo copied in Notes can be pasted", async () => {
    read.mockResolvedValue([{ types: ["image/png"], getType: async () => new Blob(["x"], { type: "image/png" }) }]);
    api.addOriginals.mockResolvedValue({ data: { id: "d1" }, error: null });
    const wrapper = original({ sourceText: "Text" });
    await flushPromises();
    await button(wrapper, de.kh.drafts["paste-photo"])!.trigger("click");
    await flushPromises();
    expect(api.addOriginals.mock.calls[0]![1][0].type).toBe("image/png");
  });

  test("says why a photo was refused and changes nothing", async () => {
    api.addOriginals.mockResolvedValue({ data: null, error: { response: { data: { detail: { code: "not_an_image" } } } } });
    read.mockResolvedValue([{ types: ["image/png"], getType: async () => new Blob(["x"], { type: "image/png" }) }]);
    const wrapper = original({ sourceText: "Text" });
    await flushPromises();
    await button(wrapper, de.kh.drafts["paste-photo"])!.trigger("click");
    await flushPromises();
    expect(toast.error).toHaveBeenCalledWith(de.kh.drafts.error.not_an_image);
    expect(wrapper.emitted("changed")).toBeUndefined();
  });

  test.each(["working", "waiting", "failed", "approved"])("a draft that is %s takes no photos", (status) => {
    expect(original({ status, sourceText: "Text" }).find("input").exists()).toBe(false);
  });
});
