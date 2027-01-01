import { flushPromises, mount, type VueWrapper } from "@vue/test-utils";
import { nextTick, reactive, ref } from "vue";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import RecipePage from "./RecipePage.vue";
import { clearPageState } from "~/composables/recipe-page/shared-state";
import type { NoUndefinedField } from "~/lib/api/types/non-generated";
import type { Recipe, RecipeIngredient } from "~/lib/api/types/recipe";

const mocks = vi.hoisted(() => ({ updateOne: vi.fn(), arrived: vi.fn(), fresh: vi.fn() })); // KH: arrived (D120), fresh (D94)

vi.mock("../RecipeIngredients.vue", () => ({ default: { render: () => null } }));
vi.mock("./RecipePageParts/RecipePageEditorToolbar.vue", () => ({ default: { render: () => null } }));
vi.mock("./RecipePageParts/RecipePageFooter.vue", () => ({ default: { render: () => null } }));
vi.mock("./RecipePageParts/RecipePageHeader.vue", () => ({ default: { render: () => null } }));
vi.mock("./RecipePageParts/RecipePageIngredientEditor.vue", () => ({ default: { render: () => null } }));
vi.mock("./RecipePageParts/RecipePageIngredientToolsView.vue", () => ({ default: { render: () => null } }));
vi.mock("./RecipePageParts/RecipePageInstructions.vue", () => ({ default: { render: () => null } }));
vi.mock("./RecipePageParts/RecipePageOrganizers.vue", () => ({ default: { render: () => null } }));
vi.mock("./RecipePageParts/RecipeParseDialog/RecipePageParseDialog.vue", () => ({ default: { render: () => null } }));
vi.mock("./RecipePageParts/RecipePageScale.vue", () => ({ default: { render: () => null } }));
vi.mock("./RecipePageParts/RecipePageInfoEditor.vue", () => ({ default: { render: () => null } }));
vi.mock("./RecipePageParts/RecipePageComments.vue", () => ({ default: { render: () => null } }));
vi.mock("~/components/Domain/Recipe/RecipePrintContainer.vue", () => ({ default: { render: () => null } }));
vi.mock("~/components/Domain/Recipe/RecipeDialogBulkAdd.vue", () => ({ default: { render: () => null } }));
vi.mock("~/components/Domain/Recipe/RecipeNotes.vue", () => ({ default: { render: () => null } }));

vi.mock("~/composables/api", () => ({
  useUserApi: () => ({
    recipes: { updateOne: mocks.updateOne },
    households: { getOne: () => Promise.resolve({ data: null }) }, // KH: useKhCanEdit asks for the recipe's household
  }),
}));
vi.mock("~/composables/use-logged-in-state", () => ({
  useLoggedInState: () => ({ isOwnGroup: ref(true) }),
}));
vi.mock("~/composables/use-navigation-warning", () => ({
  useNavigationWarning: () => ({ activateNavigationWarning: vi.fn(), deactivateNavigationWarning: vi.fn() }),
}));
vi.mock("~/composables/recipes", () => ({
  useUnitSystem: () => ({ unitSystem: ref(null) }),
  useUnitConversion: () => ({ convertIngredient: vi.fn() }),
  useRecipePermissions: () => ({ canEditRecipe: ref(true) }), // KH: useKhCanEdit asks for edit rights
}));
vi.mock("~~/kh/app/composables/use-kh-draft-revert", () => ({ useKhDraftRevert: () => ({ saved: vi.fn() }) })); // KH: it asks the API
vi.mock("~~/kh/app/composables/use-kh-step-pictures", () => ({ useKhStepPictures: () => ({ arrived: mocks.arrived }) })); // KH: same
vi.mock("~~/kh/app/composables/use-kh-fresh-recipe", () => ({ useKhFreshRecipe: () => mocks.fresh })); // KH: same
vi.mock("~~/kh/app/composables/use-kh-amounts", () => ({ useKhAmounts: vi.fn() })); // KH: it loads the amounts over the real API client
vi.mock("~/composables/use-households", () => ({
  useHouseholdSelf: () => ({ household: ref(null) }),
}));

interface RecipePageInstance {
  recipe: NoUndefinedField<Recipe>;
  instructionForm: { validate: () => Promise<{ valid: boolean }> };
  toggleIsParsing: (value: boolean) => void;
  saveParsedIngredients: (ingredients: NoUndefinedField<RecipeIngredient[]>) => Promise<void>;
  saveRecipe: () => Promise<void>;
  khEdit: () => Promise<void>; // KH
  isEditMode: boolean; // KH
}

describe("RecipePage parsing navigation", () => {
  let wrapper: VueWrapper | undefined;

  beforeEach(() => {
    vi.clearAllMocks();
    vi.stubGlobal("useDisplay", () => ({ smAndUp: ref(true) }));
    vi.stubGlobal("useMealieAuth", () => ({ user: ref({ groupSlug: "home" }) }));
    vi.stubGlobal("onBeforeRouteLeave", vi.fn());
  });

  afterEach(() => {
    wrapper?.unmount();
    wrapper = undefined;
    clearPageState("original");
    clearPageState("renamed");
    vi.unstubAllGlobals();
  });

  async function mountPage(query: Record<string, string | undefined> = { edit: "true" }) {
    const route = reactive({
      params: { groupSlug: "home", slug: "original" },
      query,
    });
    const replace = vi.fn((target: string | { query: Record<string, string | undefined> }) => {
      if (typeof target === "string") {
        route.params.slug = target.split("/").at(-1)!;
        route.query = {};
      }
      else {
        route.query = target.query;
      }
      return Promise.resolve();
    });
    vi.stubGlobal("useRoute", () => route);
    vi.stubGlobal("useRouter", () => ({ replace }));

    const recipe = {
      id: "recipe-1",
      slug: "original",
      name: "Original",
      recipeIngredient: [],
      recipeInstructions: [],
    } as unknown as NoUndefinedField<Recipe>;
    // Exercise the page's save handlers and route watchers without rendering its editors.
    wrapper = mount({ ...RecipePage, render: () => null }, {
      props: { modelValue: recipe },
    });
    await flushPromises();
    const page = wrapper.vm as unknown as RecipePageInstance;
    page.instructionForm = { validate: async () => ({ valid: true }) };
    return { page, route, replace };
  }

  test("keeps the renamed route after saving parsed ingredients and uses it for the next save", async () => {
    const { page, route, replace } = await mountPage();
    page.recipe.name = "Renamed";
    page.toggleIsParsing(true);
    await nextTick();
    const ingredients = [{ note: "2 cups flour" }] as NoUndefinedField<RecipeIngredient[]>;
    const savedRecipe = { ...page.recipe, slug: "renamed", recipeIngredient: ingredients };
    mocks.updateOne.mockResolvedValue({ data: savedRecipe, error: null });

    await page.saveParsedIngredients(ingredients);
    await flushPromises();

    expect(mocks.updateOne).toHaveBeenCalledWith("original", expect.objectContaining({ name: "Renamed", recipeIngredient: ingredients }));
    expect(replace).toHaveBeenCalledExactlyOnceWith("/g/home/r/renamed");
    expect(route.params.slug).toBe("renamed");

    await page.saveRecipe();
    await flushPromises();
    expect(mocks.updateOne).toHaveBeenLastCalledWith("renamed", expect.anything());
  });

  test("still removes an existing parse query when the dialog closes", async () => {
    const { page, route, replace } = await mountPage({ edit: "true", parse: "true" });

    page.toggleIsParsing(false);
    await flushPromises();

    expect(replace).toHaveBeenCalledOnce();
    expect(route.query).toEqual({ edit: "true", parse: undefined });
  });

  // KH: pictures in the steps (D120)
  test("saves once the photos on their way to a step have arrived", async () => {
    const { page } = await mountPage();
    let arrive = () => {};
    mocks.arrived.mockReturnValueOnce(new Promise<void>(done => (arrive = done)));
    mocks.updateOne.mockResolvedValue({ data: null, error: null });
    const saving = page.saveRecipe();
    await flushPromises();
    expect(mocks.updateOne).not.toHaveBeenCalled();
    arrive();
    await saving;
    expect(mocks.updateOne).toHaveBeenCalledOnce();
  });

  test("opens the editor once the photos on their way to a step have arrived", async () => {
    const { page } = await mountPage({});
    let arrive = () => {};
    mocks.arrived.mockReturnValueOnce(new Promise<void>(done => (arrive = done)));
    mocks.fresh.mockResolvedValueOnce({ ...page.recipe });
    const opening = page.khEdit();
    await flushPromises();
    expect(page.isEditMode).toBe(false);
    arrive();
    await opening;
    expect(page.isEditMode).toBe(true);
  });

  // KH: on a slow network the page shows the copy on the device (D94)
  test("opens the editor with the recipe as the server has it now", async () => {
    const { page } = await mountPage({});
    mocks.fresh.mockResolvedValueOnce({ ...page.recipe, name: "Changed by somebody else" });
    await page.khEdit();
    expect([page.isEditMode, page.recipe.name]).toEqual([true, "Changed by somebody else"]);
  });

  test("stays at the recipe when the server does not answer", async () => {
    const { page } = await mountPage({});
    mocks.fresh.mockResolvedValueOnce(null);
    await page.khEdit();
    expect(page.isEditMode).toBe(false);
  });

  test("a second tap on the way to the editor takes back nothing typed since", async () => {
    const { page } = await mountPage({});
    let answer = (_: object) => {};
    mocks.fresh.mockResolvedValueOnce({ ...page.recipe }).mockReturnValueOnce(new Promise(done => (answer = done)));
    const [first, second] = [page.khEdit(), page.khEdit()];
    await first;
    page.recipe.name = "Typed";
    answer({ ...page.recipe, name: "Original" });
    await second;
    expect(page.recipe.name).toBe("Typed");
  });
});
