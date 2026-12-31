// KH: the setting for the bar at the bottom of the phone: four places that each offer every entry, two entries swap, a
// freed place closes up, the last entry stays, and there is a way back to the usual bar. Saving is a fake.
import { mount } from "@vue/test-utils";
import { beforeEach, expect, test, vi } from "vitest";
import KhBarChoices from "../components/KhBarChoices.vue";
import { BAR_ENTRIES } from "../composables/use-kh-navigation";
import { khSidebar, resetKhSidebar } from "../composables/use-kh-sidebar";
import { i18n } from "~/tests/setup";
import de from "../../lang/de-DE.json";

const saveKhBar = vi.hoisted(() => vi.fn());
vi.mock("../composables/use-kh-sidebar", async original => ({ ...(await original<object>()), saveKhBar }));

i18n.global.mergeLocaleMessage("en-US", de);
vi.stubGlobal("useNuxtApp", () => ({ $globals: { icons: {} } }));
vi.stubGlobal("useRoute", () => ({ params: { groupSlug: "familie" } }));
vi.stubGlobal("useMealieAuth", () => ({ user: { value: null } }));

const Place = { name: "Place", props: ["modelValue", "items"], emits: ["update:modelValue"], template: "<div />" };
const stubs = { VSelect: Place, VList: { template: "<div><slot /></div>" }, VBtn: { template: "<button><slot /></button>" }, KhScrollbar: true };

/** The setting with BAR as the person's own bar (null: none yet), and what the four places show. */
function setting(bar: string[] | null) {
  khSidebar.bar = bar;
  const wrapper = mount(KhBarChoices, { global: { stubs } });
  const places = wrapper.findAllComponents(Place);
  return {
    wrapper,
    shown: places.map(place => place.props("modelValue")),
    offered: (place: number) => places[place]!.props("items").map((item: { value: string }) => item.value),
    choose: (place: number, key: string) => places[place]!.vm.$emit("update:modelValue", key),
  };
}

beforeEach(() => {
  resetKhSidebar();
  saveKhBar.mockReset();
});

test("starts with the usual bar and puts the chosen entry in its place", () => {
  const { shown, offered, choose } = setting(null);
  expect(shown).toEqual(["recipes", "intake", "shopping", "mealplan"]);
  expect(offered(3)).toEqual(["", ...BAR_ENTRIES]);
  choose(3, "categories");
  expect(saveKhBar).toHaveBeenCalledExactlyOnceWith(["recipes", "intake", "shopping", "categories"]);
});

test("an entry that already stands elsewhere swaps places", () => {
  setting(["recipes", "tags", "shopping"]).choose(0, "shopping");
  expect(saveKhBar).toHaveBeenCalledExactlyOnceWith(["shopping", "tags", "recipes"]);
});

test("a freed place closes up, and the last entry cannot be taken away", () => {
  const { shown, choose } = setting(["recipes", "tags", "shopping"]);
  expect(shown).toEqual(["recipes", "tags", "shopping", ""]);
  choose(1, "");
  expect(saveKhBar).toHaveBeenCalledExactlyOnceWith(["recipes", "shopping"]);
  expect(setting(["tags"]).offered(0)).toEqual([...BAR_ENTRIES]);
});

test("an entry chosen for the last place of a short bar stands behind the others", () => {
  setting(["recipes", "tags"]).choose(3, "favorites");
  setting(["recipes", "tags"]).choose(3, "recipes");
  expect(saveKhBar.mock.calls).toEqual([[["recipes", "tags", "favorites"]], [["tags", "recipes"]]]);
});

test("the way back to the usual bar shows only for an own one", async () => {
  expect(setting(null).wrapper.find("button").exists()).toBe(false);
  await setting(["tags"]).wrapper.find("button").trigger("click");
  expect(saveKhBar).toHaveBeenCalledExactlyOnceWith([]);
});
