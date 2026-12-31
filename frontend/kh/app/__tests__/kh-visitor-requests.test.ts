// KH: the page behind a share link (D115) asks the server for nothing that needs a login; each such request failed with 401.
import { beforeEach, expect, test, vi } from "vitest";
import { ref } from "vue";
import { useKhCanEdit } from "../composables/use-kh-can-edit";
import { useGroupRecipeActions } from "~/composables/use-group-recipe-actions";
import { makeRecipe } from "~/tests/factories";

const getHousehold = vi.hoisted(() => vi.fn(() => Promise.resolve({ data: null })));
const getActions = vi.hoisted(() => vi.fn(() => Promise.resolve({ data: { items: [] } })));
vi.mock("~/composables/api", () => ({
  useUserApi: () => ({ households: { getOne: getHousehold }, groupRecipeActions: { getAll: getActions } }),
}));
vi.mock("vue-i18n", async original => ({
  ...await original<typeof import("vue-i18n")>(),
  useI18n: () => ({ t: (key: string) => key }), // the menu's composable runs outside a component here
}));
vi.mock("~/composables/recipes", () => ({ useRecipePermissions: () => ({ canEditRecipe: ref(false) }) }));

/** Opens a page as somebody signed in to the group, or as a visitor. */
function open(signedIn: boolean) {
  vi.stubGlobal("useMealieAuth", () => ({ user: ref(signedIn ? { id: "u1", groupSlug: "home" } : null) }));
}

beforeEach(() => {
  [getHousehold, getActions].forEach(mock => mock.mockClear());
  vi.stubGlobal("useRoute", () => ({ params: { groupSlug: "home" }, query: {} }));
});

test("only a signed-in user's page asks for the recipe's household", () => {
  open(false);
  useKhCanEdit(makeRecipe({ householdId: "h1" }) as never);
  expect(getHousehold).not.toHaveBeenCalled();
  open(true);
  useKhCanEdit(makeRecipe({ householdId: "h1" }) as never);
  expect(getHousehold).toHaveBeenCalledExactlyOnceWith("h1");
});

test("only a signed-in user's menu asks for the household's recipe actions", () => {
  open(false);
  useGroupRecipeActions();
  expect(getActions).not.toHaveBeenCalled();
  open(true);
  useGroupRecipeActions();
  expect(getActions).toHaveBeenCalledOnce();
});
