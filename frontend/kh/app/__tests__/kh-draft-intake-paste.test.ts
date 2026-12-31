// KH: the intake's paste buttons and recording: a link out of a share message, text added below, a copied picture
// among the photos, a message when nothing fits or access is refused, and record-or-file for audio. The clipboard,
// the server and the recorder are fakes.
import { config, enableAutoUnmount, flushPromises, mount } from "@vue/test-utils";
import { createI18n } from "vue-i18n";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import KhDraftIntake from "../components/KhDraftIntake.vue";
import de from "../../lang/de-DE.json";

const toast = vi.hoisted(() => ({ info: vi.fn(), error: vi.fn() }));
vi.mock("~/composables/use-toast", () => ({ alert: toast }));
vi.mock("../composables/use-kh-ai", () => ({
  aiHintKey: () => null,
  useKhAiApi: () => ({ status: async () => ({ data: null }) }),
}));
vi.mock("../composables/use-kh-addons", () => ({ khAddons: { enabled: { whisper: true } } }));
vi.mock("../composables/use-kh-connection", () => ({ useKhOnline: () => ref(true) }));
vi.mock("../composables/use-kh-drafts", () => ({
  asksForTextInstead: () => false,
  errorText: () => "",
  fileSummary: () => "",
  requestError: () => ({}),
  useKhDraftsApi: () => ({}),
}));

const readText = vi.fn();
const read = vi.fn();
const icons = new Proxy({}, { get: () => "icon" });
// the form's $t would reach the global test i18n first, which holds Mealie's texts only (this file runs on its own)
config.global.plugins = [];
URL.createObjectURL = () => "blob:x"; // jsdom has no previews
URL.revokeObjectURL = () => {};
enableAutoUnmount(afterEach); // a preview left behind keeps asking for its size after the file is done

function setup() {
  const i18n = createI18n({ legacy: false, locale: "de", messages: { de } });
  return mount(KhDraftIntake, {
    props: { sharedLink: "", sharedText: "" },
    global: {
      plugins: [createVuetify({ components }), i18n],
      mocks: { $globals: { icons } },
      stubs: { KhPhotoMove: true, KhAudioRecorder: { template: "<div class='recorder' />" } },
    },
  });
}

async function press(wrapper: ReturnType<typeof setup>, label: string) {
  await wrapper.findAll("button").find(button => button.text().trim() === label)!.trigger("click");
  await flushPromises();
}

describe("KhDraftIntake paste and record", () => {
  beforeEach(() => {
    // on the real navigator: Vuetify reads its user agent
    Object.defineProperty(navigator, "clipboard", { value: { readText, read }, configurable: true });
    vi.stubGlobal("useNuxtApp", () => ({ $globals: { icons }, $khFeatures: { media: true } }));
    vi.stubGlobal("ResizeObserver", class { observe() {} unobserve() {} disconnect() {} }); // the growing text field
    readText.mockReset();
    read.mockReset();
    toast.info.mockReset();
    toast.error.mockReset();
  });
  afterEach(() => vi.unstubAllGlobals());

  test("the link comes out of a share message into the field, and nothing is sent yet", async () => {
    readText.mockResolvedValue("Schau mal: https://rezepte.example/kuchen");
    const wrapper = setup();
    await flushPromises();
    await press(wrapper, "Link");
    await press(wrapper, de.kh.drafts.paste);
    expect((wrapper.find("input[type='url']").element as HTMLInputElement).value).toBe("https://rezepte.example/kuchen");
  });

  test("pasted text goes below what the field holds", async () => {
    readText.mockResolvedValue("  200 g Mehl  ");
    const wrapper = setup();
    await flushPromises();
    await press(wrapper, "Text");
    await wrapper.find("textarea").setValue("Kuchen");
    await press(wrapper, de.kh.drafts.paste);
    expect((wrapper.find("textarea").element as HTMLTextAreaElement).value).toBe("Kuchen\n\n200 g Mehl");
  });

  test("says when no link is there and when access is refused", async () => {
    readText.mockResolvedValue("nur Text");
    const wrapper = setup();
    await flushPromises();
    await press(wrapper, "Link");
    await press(wrapper, de.kh.drafts.paste);
    expect(toast.info).toHaveBeenCalledWith(de.kh.drafts["paste-no-link"]);
    readText.mockRejectedValue(new DOMException("no", "NotAllowedError"));
    await press(wrapper, de.kh.drafts.paste);
    expect(toast.error).toHaveBeenCalledWith(de.kh.drafts["paste-denied"]);
  });

  test("a copied picture joins the photos", async () => {
    read.mockResolvedValue([{ types: ["image/png"], getType: async () => new Blob(["x"], { type: "image/png" }) }]);
    const wrapper = setup();
    await flushPromises();
    await press(wrapper, de.kh.drafts.source.image);
    await press(wrapper, de.kh.drafts["paste-photo"]);
    expect(wrapper.findAll(".kh-photo")).toHaveLength(1);
  });

  test("audio offers recording next to the file choice and opens no file picker by itself", async () => {
    vi.stubGlobal("isSecureContext", true);
    vi.stubGlobal("MediaRecorder", function MediaRecorder() {});
    Object.defineProperty(navigator, "mediaDevices", { value: { getUserMedia: vi.fn() }, configurable: true });
    const click = vi.spyOn(HTMLInputElement.prototype, "click");
    const wrapper = setup();
    await flushPromises();
    await press(wrapper, de.kh.drafts.source.media);
    expect(wrapper.find(".recorder").exists()).toBe(true);
    expect(wrapper.text()).toContain(de.kh.drafts["choose-media"]);
    expect(click).not.toHaveBeenCalled();
    click.mockRestore();
  });
});
