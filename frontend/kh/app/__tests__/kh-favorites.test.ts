// KH: the page with the person's favorites: it asks for their recipes only, says how to add one when there are none yet,
// and a tag on a card leads to all recipes with that tag. Mealie's list of cards is a fake.
import { mount } from "@vue/test-utils";
import { expect, test, vi } from "vitest";
import KhFavorites from "../pages/g/[groupSlug]/favoriten.vue";
import { i18n } from "~/tests/setup";
import de from "../../lang/de-DE.json";

const { push, connection } = vi.hoisted(() => ({ push: vi.fn(), connection: { online: true } }));
vi.mock("../composables/use-kh-connection", () => ({ useKhOnline: () => computed(() => connection.online) }));
vi.mock("~/composables/recipes", () => ({
  useLazyRecipes: () => {
    const recipes = ref<unknown[]>([]);
    return { recipes, replaceRecipes: (list: unknown[]) => (recipes.value = list), appendRecipes: vi.fn() };
  },
}));
vi.mock("~/components/Domain/Recipe/RecipeCardSection.vue", () => ({ default: { name: "Cards", props: ["query", "recipes"], template: "<div />" } }));
vi.mock("~/composables/use-recipe-explorer-search", () => ({
  getFavoritesRoute: (_group: string, id: string) => ({ query: { queryFilter: `favorites of ${id}` } }),
}));
i18n.global.mergeLocaleMessage("en-US", de);
vi.stubGlobal("definePageMeta", () => {});
vi.stubGlobal("useSeoMeta", () => {});
vi.stubGlobal("useRouter", () => ({ push }));
vi.stubGlobal("useRoute", () => ({ params: { groupSlug: "familie" } }));
vi.stubGlobal("useMealieAuth", () => ({ user: { value: { id: "u1" } } }));

/** The page and its list of cards. */
function page() {
  const wrapper = mount(KhFavorites, { global: { mocks: { $globals: { icons: {} } }, stubs: { VContainer: { template: "<div><slot /></div>" } } } });
  return { wrapper, cards: wrapper.findComponent({ name: "Cards" }) };
}

test("shows the person's own favorites, and no hint before the answer is there", () => {
  const { wrapper, cards } = page();
  expect(cards.props("query")).toEqual({ queryFilter: "favorites of u1" });
  expect(wrapper.text()).toBe("");
});

test("without favorites it says how to add one", async () => {
  const { wrapper, cards } = page();
  await cards.vm.$emit("replaceRecipes", []);
  expect(wrapper.text()).toBe(de.kh.favorites.empty);
  await cards.vm.$emit("replaceRecipes", [{ id: "r1" }]);
  expect(wrapper.text()).toBe("");
  expect(cards.props("recipes")).toEqual([{ id: "r1" }]);
});

test("without a connection it does not claim that there are none", async () => {
  connection.online = false;
  const { wrapper, cards } = page();
  await cards.vm.$emit("replaceRecipes", []);
  expect(wrapper.text()).toBe(de.kh.connection.needs);
  connection.online = true;
});

test("a tag on a card leads to all recipes with it", async () => {
  await page().cards.vm.$emit("itemSelected", { id: "t1" }, "tags");
  expect(push).toHaveBeenCalledExactlyOnceWith("/g/familie?tags=t1");
});
