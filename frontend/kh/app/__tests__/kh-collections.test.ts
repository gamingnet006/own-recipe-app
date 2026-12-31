// KH: tests for the collections list: the rows and their order, the target of "Collections" in the menus, the ⋮ menu
// entries that only people who organize get, and what an empty list says.
import { mount } from "@vue/test-utils";
import { describe, expect, test, vi } from "vitest";
import { barTargets, moreSections, sidebarTargets } from "../composables/use-kh-navigation";
import { collectionMenu, collectionRows } from "../lib/collections";
import khTexts from "../../lang/en-US.json";
import khTextsDe from "../../lang/de-DE.json";
import KhCollections from "../pages/g/[groupSlug]/sammlungen.vue";
import { i18n } from "~/tests/setup";

const connection = vi.hoisted(() => ({ online: true }));
vi.mock("../composables/use-kh-connection", () => ({ useKhOnline: () => computed(() => connection.online) }));
vi.mock("~/composables/store/use-cookbook-store", () => ({ useCookbookStore: () => ({ store: ref([]) }) }));
vi.mock("~/composables/use-users/preferences", () => ({ useCookbookPreferences: () => ref({ hideOtherHouseholds: false }) }));
i18n.global.mergeLocaleMessage("en-US", khTexts);

const book = (id: string, position: number, householdId = "h1") =>
  ({ id, name: `Book ${id}`, slug: `book-${id}`, position, householdId });

describe("collectionRows", () => {
  test("ordered by position, each leading to Mealie's page of that collection", () => {
    const rows = collectionRows([book("b", 1), book("a", 0)], "familie", "h1", false);
    expect(rows).toEqual([
      { id: "a", name: "Book a", to: "/g/familie/cookbooks/book-a" },
      { id: "b", name: "Book b", to: "/g/familie/cookbooks/book-b" },
    ]);
  });
  test("other households' collections are hidden only when the person chose so", () => {
    const all = [book("a", 0), book("x", 1, "h2")];
    expect(collectionRows(all, "familie", "h1", false).map(row => row.id)).toEqual(["a", "x"]);
    expect(collectionRows(all, "familie", "h1", true).map(row => row.id)).toEqual(["a"]);
  });
  test("no collections, no rows", () => {
    expect(collectionRows([], "familie", "h1", false)).toEqual([]);
  });
});

describe("collectionMenu", () => {
  test("the list offers to manage, a collection's page to edit and delete", () => {
    expect(collectionMenu("list", true).map(entry => entry.event)).toEqual(["manage"]);
    expect(collectionMenu("page", true).map(entry => entry.event)).toEqual(["edit", "delete"]);
  });
  test("without the permission there is no entry", () => {
    expect(collectionMenu("list", false)).toEqual([]);
    expect(collectionMenu("page", false)).toEqual([]);
  });
});

describe("navigation", () => {
  test("Collections in the side menu and under More opens the list, not the management page", () => {
    const side = sidebarTargets("familie").find(target => target.key === "cookbooks");
    const more = moreSections("familie").plan.find(target => target.key === "cookbooks");
    expect(side?.to).toBe("/g/familie/sammlungen");
    expect(more?.to).toBe("/g/familie/sammlungen");
    expect(barTargets("familie").some(target => target.key === "cookbooks")).toBe(false);
  });
});

describe("the page without collections", () => {
  /** What the page says. */
  function text() {
    vi.stubGlobal("definePageMeta", () => {});
    vi.stubGlobal("useSeoMeta", () => {});
    vi.stubGlobal("useNuxtApp", () => ({ $globals: { icons: {} } }));
    vi.stubGlobal("useRouter", () => ({}));
    vi.stubGlobal("useRoute", () => ({ params: { groupSlug: "familie" } }));
    vi.stubGlobal("useMealieAuth", () => ({ user: { value: { canOrganize: true } } }));
    const slot = { template: "<div><slot /></div>" };
    const wrapper = mount(KhCollections, { global: { mocks: { $globals: { icons: {} } }, stubs: { VContainer: slot, VBtn: slot, VList: true, VListItem: true, BaseMenu: { template: "<i />" } } } });
    return wrapper.text().replace(khTexts.kh.collections.title, "").trim();
  }

  test("offers to make one, but claims nothing without a connection", () => {
    expect(text()).toBe(khTexts.kh.collections.empty + khTexts.kh.collections.new);
    connection.online = false;
    expect(text()).toBe(khTexts.kh.connection.needs);
    connection.online = true;
  });
});

describe("texts", () => {
  test("the new texts exist in German and English", () => {
    for (const key of ["manage", "new", "empty"] as const) {
      expect(khTexts.kh.collections[key], key).toBeTruthy();
      expect(khTextsDe.kh.collections[key], key).toBeTruthy();
    }
  });
});
