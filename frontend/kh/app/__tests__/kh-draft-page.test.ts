// KH: the review page of one draft: the AI's second reading replaces what the page kept from the first, and nothing is
// saved as a recipe when a change of the preview still on its way fails. The server is a fake.
import { config, flushPromises, mount } from "@vue/test-utils";
import { createI18n } from "vue-i18n";
import { beforeEach, describe, expect, test, vi } from "vitest";
import DraftPage from "../pages/g/[groupSlug]/drafts/[id].vue";
import { makeRecipe } from "~/tests/factories";
import de from "../../lang/de-DE.json";

const api = vi.hoisted(() => ({ get: vi.fn(), edit: vi.fn(), approve: vi.fn(), retry: vi.fn(), discard: vi.fn() }));
vi.mock("../composables/use-kh-drafts", async original => ({ ...await original<object>(), useKhDraftsApi: () => api }));
vi.mock("~/composables/use-toast", () => ({ alert: { error: vi.fn() } }));
config.global.plugins = []; // the page's $t would reach the global test i18n first, which holds Mealie's texts only

const draft = (servings: number) => ({
  id: "d1", status: "ready", sourceType: "text", warnings: [], recipe: makeRecipe({ name: "Kuchen", recipeServings: servings }),
});
const slotted = { template: "<div><slot /></div>" };

async function setup() {
  const wrapper = mount(DraftPage, {
    global: {
      plugins: [createI18n({ legacy: false, locale: "de", messages: { de }, missingWarn: false, fallbackWarn: false })],
      mocks: { $globals: { icons: {} } },
      stubs: {
        VContainer: slotted, VRow: slotted, VCol: slotted, VSpacer: true, VAlert: slotted, VNumberInput: true, VTextField: true,
        VCardText: true, BaseDialog: true, BasePageTitle: true, KhDraftNoSteps: true, KhDraftNoAi: { template: "<i class='ai' @click=\"$emit('ai')\" />" },
        KhDraftReadBy: true, KhDraftWarnings: { props: ["warnings"], template: "<i class='hints'>{{ warnings.map(w => w.kind) }}</i>" },
        KhDraftOriginal: true, KhDraftProgress: true, KhDraftWhere: true, KhDraftTags: true,
        KhDraftAddPhoto: { name: "KhDraftAddPhoto", emits: ["added"], template: "<i class='add-photo' />" },
        KhDraftReview: { name: "KhDraftReview", props: ["edit"], template: "<div />" },
        VBtn: { template: "<button><slot /></button>" },
      },
    },
  });
  await flushPromises();
  return wrapper;
}

async function press(wrapper: Awaited<ReturnType<typeof setup>>, label: string) {
  await wrapper.findAll("button").find(button => button.text() === label)!.trigger("click");
  await flushPromises();
}

describe("the review page of a draft", () => {
  beforeEach(() => {
    Object.values(api).forEach(call => call.mockReset().mockResolvedValue({ data: null, error: null }));
    vi.stubGlobal("definePageMeta", () => {});
    vi.stubGlobal("useSeoMeta", () => {});
    vi.stubGlobal("useNuxtApp", () => ({ $globals: { icons: {} } }));
    vi.stubGlobal("useRoute", () => ({ params: { id: "d1", groupSlug: "home" } }));
    vi.stubGlobal("useRouter", () => ({ push: vi.fn() }));
    vi.stubGlobal("useDisplay", () => ({ width: ref(400) }));
    vi.stubGlobal("useMealieAuth", () => ({ user: ref(null) }));
  });

  test("a second reading by the AI is what is saved, not the numbers of the first", async () => {
    api.get.mockResolvedValue({ data: draft(4), error: null });
    const wrapper = await setup();
    api.get.mockResolvedValue({ data: draft(12), error: null });
    await wrapper.find(".ai").trigger("click");
    await flushPromises();
    await press(wrapper, de.kh.drafts.approve);
    expect(api.approve.mock.calls[0]![2].recipeServings).toBe(12);
  });

  test("names who added the recipe", async () => {
    api.get.mockResolvedValue({ data: { ...draft(4), userName: "Anna Beispiel" }, error: null });
    expect((await setup()).text()).toContain(`${de.kh.drafts.who.title}Anna Beispiel`);
    api.get.mockResolvedValue({ data: { ...draft(4), userName: "" }, error: null }); // the account is gone
    expect((await setup()).text()).not.toContain(de.kh.drafts.who.title);
  });

  test("a note whose photo did not come along says so until the photo is added", async () => {
    const hint = (kind: string) => ({ kind, name: "", recipeSlug: null, draftId: null });
    api.get.mockResolvedValue({ data: { ...draft(4), warnings: [hint("photo_missing"), hint("time_unusual")] }, error: null });
    const wrapper = await setup();
    expect(wrapper.find(".hints").text()).toBe("[\n  \"time_unusual\"\n]"); // the banner says the other one
    wrapper.findComponent({ name: "KhDraftAddPhoto" }).vm.$emit("added", { ...draft(4), originalFiles: ["original-1.webp"] });
    await flushPromises();
    expect(wrapper.find(".add-photo").exists()).toBe(false);
  });

  test("a change that fails on its way stops the saving; the next tap saves", async () => {
    api.get.mockResolvedValue({ data: draft(4), error: null });
    const wrapper = await setup();
    let answer = (_: object) => {};
    api.edit.mockReturnValueOnce(new Promise((resolve) => { answer = resolve; }));
    const edit = wrapper.findComponent({ name: "KhDraftReview" }).props("edit") as (body: object) => Promise<boolean>;
    const first = edit({ name: "Omas Kuchen" });
    const second = edit({ step: { index: 0, text: "Rühren." } });
    api.edit.mockResolvedValue({ data: draft(4), error: null });
    await press(wrapper, de.kh.drafts.approve);
    answer({ data: null, error: {} });
    expect([await first, await second]).toEqual([false, true]);
    await flushPromises();
    expect(api.approve).not.toHaveBeenCalled();
    await press(wrapper, de.kh.drafts.approve);
    expect(api.approve).toHaveBeenCalledOnce();
  });
});
