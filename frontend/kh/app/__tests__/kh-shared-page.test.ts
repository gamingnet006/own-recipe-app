// KH: the page behind a share link or a printed code (D115) for a reader without a login: it prints as it is, its address
// can be copied, its timers show and ring, back, linked recipes and timers do not end at the login, and a link that is
// gone says so. The family's page stays.
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { ref } from "vue";
import KhRecipeHeader from "../components/KhRecipeHeader.vue";
import KhTimers from "../components/KhTimers.vue";
import { setKhAddons } from "../composables/use-kh-addons";
import { clearKhTimers, useKhTimers } from "../composables/use-kh-timers";
import { DEFAULT_ADDONS } from "../lib/addons";
import RecipeIngredientListItem from "~/components/Domain/Recipe/RecipeIngredientListItem.vue";
import SharedLayout from "~/layouts/basic.vue";
import SharedPage from "~/pages/g/[groupSlug]/shared/r/[id].vue";
import { makeRecipe } from "~/tests/factories";
import { i18n } from "~/tests/setup";
import en from "../../lang/en-US.json";

const nothing = vi.hoisted(() => ({ default: { render: () => null } }));
const toast = vi.hoisted(() => ({ success: vi.fn(), error: vi.fn() }));
const getShared = vi.hoisted(() => vi.fn());
const get = vi.hoisted(() => vi.fn(() => Promise.resolve({ data: { r1: "Anna" } }))); // who added which recipe
vi.mock("~/composables/use-toast", () => ({ alert: toast }));
vi.mock("~/composables/use-locales", () => ({ useLocales: () => ({ locales: [], locale: ref("en-US") }) }));
vi.mock("~/composables/api/api-client", () => ({ usePublicApi: () => ({ shared: { getShared } }), useRequests: () => ({ get }) }));
vi.mock("~/composables/api", () => ({ useStaticRoutes: () => ({ recipeImage: vi.fn(), recipeSmallImage: vi.fn() }) }));
vi.mock("../composables/use-kh-can-edit", () => ({ useKhCanEdit: () => false }));
vi.mock("../components/KhOriginBadge.vue", () => nothing);
vi.mock("../components/KhScaleSheet.vue", () => nothing);
vi.mock("~/components/Layout/LayoutParts/AppHeader.vue", () => nothing);
vi.mock("~/components/Layout/LayoutParts/TheSnackbar.vue", () => nothing);
vi.mock("~/components/Domain/Recipe/RecipePage/RecipePage.vue", () => nothing);
vi.mock("~/components/Domain/Recipe/RecipeImageLightbox.vue", () => nothing);
vi.mock("~/components/Domain/Recipe/RecipeFavoriteBadge.vue", () => nothing);
vi.mock("~/components/Domain/Recipe/RecipeLastMade.vue", () => nothing);
vi.mock("~/components/Domain/Recipe/RecipeContextMenu/RecipeContextMenuContent.vue", () => ({
  default: { emits: ["print"], template: "<button class='print' @click=\"$emit('print')\" />" }, // Mealie's own "Print"
}));

i18n.global.mergeLocaleMessage("en-US", en);

const SHARED = { name: "g-groupSlug-shared-r-id", path: "/g/home/shared/r/t1", params: { groupSlug: "home", id: "t1" } };
const RECIPE = { name: "g-groupSlug-r-slug", path: "/g/home/r/brot", params: { groupSlug: "home", slug: "brot" } };
const slotted = { template: "<div><slot name='activator' :props='{}' /><slot /></div>" };
const push = vi.fn();
const navigateTo = vi.fn();
const writeText = vi.fn();

/** Opens ROUTE, signed in to the group or not. */
function open(route: object, loggedIn: boolean) {
  vi.stubGlobal("useRoute", () => ({ query: {}, ...route }));
  vi.stubGlobal("useMealieAuth", () => ({ loggedIn: ref(loggedIn), user: ref(loggedIn ? { groupSlug: "home" } : null) }));
}

beforeEach(() => {
  [push, navigateTo, writeText, getShared, toast.success, toast.error].forEach(mock => mock.mockReset());
  setKhAddons({ flags: DEFAULT_ADDONS, enabled: DEFAULT_ADDONS, unavailable: [] });
  vi.stubGlobal("navigateTo", navigateTo);
  vi.stubGlobal("useRouter", () => ({ push }));
  vi.stubGlobal("useNuxtApp", () => ({ $globals: { icons: {} }, $config: { public: {} } }));
  vi.stubGlobal("definePageMeta", () => {});
  vi.stubGlobal("useSeoMeta", () => {});
  vi.stubGlobal("useAsyncData", async (_key: string, load: () => Promise<unknown>) => ({ data: ref(await load()) }));
  vi.stubGlobal("print", vi.fn());
  Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
});

describe("the head of the recipe", () => {
  function head() {
    const wrapper = mount(KhRecipeHeader, {
      props: { recipe: makeRecipe({ id: "r1", name: "Brot", slug: "brot", recipeServings: 4 }) as never, scale: 1 },
      global: {
        mocks: { $globals: { icons: {} } },
        stubs: {
          SafeMarkdown: true, SafeInlineHtml: true, VIcon: true, VImg: true, VSpacer: true,
          VMenu: slotted, VCard: slotted, VList: slotted,
          VBtn: { template: "<button><slot /></button>" },
          VListItem: { props: ["title"], template: "<button>{{ title }}</button>" },
        },
      },
    });
    return {
      name: () => wrapper.get("h1").text(),
      back: () => wrapper.find("[aria-label='Back']"),
      copyLink: () => wrapper.findAll("button").find(button => button.text() === "Copy link"),
      print: () => wrapper.find(".print").trigger("click"),
    };
  }

  test("a visitor prints the page itself; the recipe card asks for the login", async () => {
    open(SHARED, false);
    await head().print();
    expect(window.print).toHaveBeenCalledOnce();
    expect(push).not.toHaveBeenCalled();
  });

  test("a visitor copies the page's address to keep it", async () => {
    open(SHARED, false);
    writeText.mockResolvedValueOnce(undefined).mockRejectedValueOnce(new Error("not allowed"));
    const { copyLink } = head();
    await copyLink()!.trigger("click");
    await flushPromises();
    expect(writeText).toHaveBeenCalledExactlyOnceWith(`${window.location.origin}/g/home/shared/r/t1`);
    expect(toast.success).toHaveBeenCalledExactlyOnceWith("Recipe link copied to clipboard");
    await copyLink()!.trigger("click");
    await flushPromises();
    expect(toast.error).toHaveBeenCalledExactlyOnceWith("Failed to copy to the clipboard.");
  });

  test("only the family reads who added the recipe", async () => {
    open(SHARED, false);
    const visitor = head();
    await flushPromises();
    expect(visitor.name()).toBe("Brot");
    expect(get).not.toHaveBeenCalled();
    open(RECIPE, true);
    const family = head();
    await flushPromises();
    expect(family.name()).toBe("Brot (Anna)");
  });

  test("a visitor has no way back: there is only the login", () => {
    open(SHARED, false);
    expect(head().back().exists()).toBe(false);
  });

  test("the family keeps back and the recipe card, and shares over its own menu", async () => {
    open(RECIPE, true);
    const { back, copyLink, print } = head();
    expect(back().exists()).toBe(true);
    expect(copyLink()).toBeUndefined();
    await print();
    expect(push).toHaveBeenCalledExactlyOnceWith({ path: "/g/home/kochbuch/rezept/brot", query: { servings: 4 } });
    expect(window.print).not.toHaveBeenCalled();
  });
});

describe("a recipe used as an ingredient", () => {
  function line() {
    const ingredient = { quantity: 1, referencedRecipe: { name: "Hefeteig", slug: "hefeteig" } };
    return mount(RecipeIngredientListItem, {
      props: { ingredient: ingredient as never },
      global: { stubs: { SafeMarkdown: { props: ["source"], template: "<span v-html='source' />" } } },
    });
  }

  test("shows as plain text to a visitor and links to its page for the family", () => {
    open(SHARED, false);
    expect(line().text()).toContain("Hefeteig");
    expect(line().find("a").exists()).toBe(false);
    open(SHARED, true);
    expect(line().get("a").attributes("href")).toBe("/g/home/r/hefeteig");
  });
});

describe("a timer", () => {
  afterEach(clearKhTimers);

  test("is listed on the page behind the link, where it also rings", () => {
    const bar = { props: { compact: Boolean }, template: "<i :data-compact='compact' />" };
    const wrapper = mount(SharedLayout, {
      global: { stubs: { KhTimers: bar, NuxtPage: true, VApp: slotted, VMain: slotted, VScrollXTransition: slotted } },
    });
    expect(wrapper.find("[data-compact='true']").exists()).toBe(true);
  });

  test("leads the family to its recipe, and a visitor nowhere", () => {
    useKhTimers().start({ seconds: 60, upperSeconds: null } as never, "Step 1 · 1 min", "brot", 0);
    const bar = () => mount(KhTimers, {
      global: {
        mocks: { $globals: { icons: {} } },
        stubs: { VFooter: slotted, VBtn: slotted, VIcon: true, NuxtLink: { props: ["to"], template: "<a :href='to'><slot /></a>" } },
      },
    });
    open(SHARED, false);
    expect(bar().text()).toContain("Step 1 · 1 min");
    expect(bar().find("a").exists()).toBe(false);
    open(SHARED, true);
    expect(bar().get("a").attributes("href")).toBe("/g/home/r/brot?step=1");
  });
});

describe("a link that no longer opens a recipe", () => {
  async function openLink(status: number) {
    open(SHARED, false);
    vi.spyOn(console, "error").mockImplementation(() => {}); // Mealie logs it
    getShared.mockResolvedValue({ data: null, error: { response: { status } } });
    mount({ components: { SharedPage }, template: "<Suspense><SharedPage /></Suspense>" }, { global: { stubs: { ClientOnly: slotted } } });
    await flushPromises();
  }

  test("says so instead of asking for a login", async () => {
    await openLink(404);
    expect(navigateTo).toHaveBeenCalledExactlyOnceWith("/api/kh/print/r/t1", { external: true, replace: true });
    expect(push).not.toHaveBeenCalled();
  });

  test("another error is not said to be a missing recipe", async () => {
    await openLink(500);
    expect(navigateTo).not.toHaveBeenCalled();
  });
});
