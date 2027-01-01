// KH: tests for the recipe an editor starts from (D94): read past the copy on the device, which may be older than what
// somebody else saved since. A long wait and a failure say so, and without the server the recipe shows, not the editor.
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { ref } from "vue";
import { useKhFreshRecipe } from "../composables/use-kh-fresh-recipe";
import { offlineCaching } from "../lib/offline";
import RecipeRoute from "~/pages/g/[groupSlug]/r/[slug]/index.vue";
import { i18n } from "~/tests/setup";
import en from "../../lang/en-US.json";

const getOne = vi.hoisted(() => vi.fn());
const toast = vi.hoisted(() => ({ error: vi.fn(), info: vi.fn() }));
vi.mock("~/composables/api", () => ({ useUserApi: () => ({ recipes: { getOne } }) }));
vi.mock("~/composables/api/api-client", () => ({ usePublicExploreApi: vi.fn() }));
vi.mock("~/composables/recipes", () => import("~/composables/recipes/use-recipe"));
vi.mock("~/composables/use-logged-in-state", () => ({ useLoggedInState: () => ({ isOwnGroup: ref(true) }) }));
vi.mock("~/composables/use-toast", () => ({ alert: toast }));
vi.mock("~/components/Domain/Recipe/RecipePage/RecipePage.vue", () => ({
  default: { props: ["modelValue"], template: "<p>{{ modelValue.name }}</p>" },
}));

i18n.global.mergeLocaleMessage("en-US", en);

beforeEach(() => {
  [getOne, toast.error, toast.info].forEach(mock => mock.mockReset());
  vi.useFakeTimers();
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("the recipe for an editor", () => {
  /** A page that asks for the recipe "brot", and its answer. */
  function ask() {
    let fresh!: ReturnType<typeof useKhFreshRecipe>;
    const page = mount({ setup: () => { fresh = useKhFreshRecipe(); }, render: () => null });
    const answer = vi.fn();
    fresh("brot").then(answer);
    return { page, answer };
  }

  test("is the one on the server, not the copy on the device", async () => {
    getOne.mockResolvedValue({ data: { name: "Brot" } });
    const { answer } = ask();
    await vi.advanceTimersByTimeAsync(5000);
    expect(answer).toHaveBeenCalledWith({ name: "Brot" });
    const address = `https://kochheft.test/api/recipes/${getOne.mock.calls[0]![0]}`;
    expect(offlineCaching().filter(({ urlPattern }) => urlPattern instanceof RegExp && urlPattern.test(address))).toEqual([]);
    expect(toast.info).not.toHaveBeenCalled(); // it came at once
  });

  test("says so when it takes long", async () => {
    getOne.mockReturnValue(new Promise(() => {}));
    ask();
    await vi.advanceTimersByTimeAsync(5000);
    expect(toast.info).toHaveBeenCalledExactlyOnceWith("Loading recipe...");
  });

  test("says so when the server does not answer", async () => {
    getOne.mockResolvedValue({ data: null });
    const { answer } = ask();
    await flushPromises();
    expect(answer).toHaveBeenCalledWith(null);
    expect(toast.error).toHaveBeenCalledExactlyOnceWith("Needs a connection");
  });

  test("does nothing more once the page was left", async () => {
    let arrive = (_: object) => {};
    getOne.mockReturnValue(new Promise(done => (arrive = done)));
    const { page, answer } = ask();
    page.unmount();
    arrive({ data: null });
    await vi.advanceTimersByTimeAsync(5000);
    expect([answer, toast.info, toast.error].filter(mock => mock.mock.calls.length)).toEqual([]);
  });
});

describe("the recipe's page", () => {
  const replace = vi.fn(() => Promise.resolve());

  /** Opens it with QUERY behind its address. */
  async function open(query: Record<string, string>) {
    replace.mockClear();
    vi.stubGlobal("useRoute", () => ({ params: { groupSlug: "home", slug: "brot" }, query, meta: {} }));
    vi.stubGlobal("useRouter", () => ({ replace }));
    vi.stubGlobal("useMealieAuth", () => ({ user: ref(null) }));
    vi.stubGlobal("useSeoMeta", () => {});
    const page = mount(RecipeRoute);
    await flushPromises();
    return page;
  }
  const asked = () => getOne.mock.calls.map(([slug]) => slug);

  test("opens the editor with the recipe as the server has it now", async () => {
    getOne.mockResolvedValue({ data: { name: "Brot" } });
    const page = await open({ edit: "true" });
    expect([page.text(), asked()]).toEqual(["Brot", ["brot?now"]]);
    expect(replace).not.toHaveBeenCalled();
  });

  test("shows the recipe instead of the editor when the server does not answer", async () => {
    getOne.mockResolvedValueOnce({ data: null }).mockResolvedValueOnce({ data: { name: "Brot" } });
    const page = await open({ edit: "true", khFocus: "steps" });
    expect([page.text(), asked()]).toEqual(["Brot", ["brot?now", "brot"]]);
    expect(replace).toHaveBeenCalledExactlyOnceWith({ query: { edit: undefined, khFocus: "steps" } });
  });

  test("shows the recipe from the device where nobody edits it", async () => {
    getOne.mockResolvedValue({ data: { name: "Brot" } });
    const page = await open({});
    expect([page.text(), asked()]).toEqual(["Brot", ["brot"]]);
  });
});
