// KH: tests for the background fill of the offline cache as the layout starts it: only with a service worker in control,
// because nothing loaded before that is kept, and with the answers the app needs to start.
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { useKhOfflineSync } from "../composables/use-kh-offline-sync";
import { START_ANSWERS } from "../lib/offline";

const get = vi.hoisted(() => vi.fn());
const recipes = vi.hoisted(() => ({ getAll: vi.fn(), getOne: vi.fn(), itemRoute: (slug: string) => `/api/recipes/${slug}` }));
vi.mock("~/composables/api/api-client", () => ({
  useRequests: () => ({ get }),
  useUserApi: () => ({ recipes, mealplans: { getAll: vi.fn() } }),
}));
vi.mock("~/composables/api", () => ({ useStaticRoutes: () => ({ recipeSmallImage: () => "/photo" }) }));
vi.mock("~/composables/use-households", () => ({ useHouseholdSelf: () => ({ household: ref(null) }) }));
vi.mock("../composables/use-kh-connection", () => ({ useKhOnline: () => ref(true), onKhReconnect: () => {} }));
vi.mock("../composables/use-kh-addons", () => ({ khAddons: { userId: "u1", enabled: { offline: true } } }));

/** The browser's service workers; the page has no one in control yet. */
const workers = Object.assign(new EventTarget(), { controller: null as object | null });

/** The signed-in app opens; the fill starts 3 seconds later. */
async function openApp() {
  mount({ setup: () => (useKhOfflineSync(), () => null) });
  await vi.advanceTimersByTimeAsync(3000);
}

beforeEach(() => {
  vi.useFakeTimers();
  localStorage.clear();
  vi.stubGlobal("useMealieAuth", () => ({ user: ref({ id: "u1" }) }));
  vi.stubGlobal("caches", { match: async () => undefined });
  Object.defineProperty(navigator, "serviceWorker", { value: workers, configurable: true });
  workers.controller = null;
  get.mockReset().mockResolvedValue({ data: {} });
  recipes.getAll.mockReset().mockResolvedValue({ data: { items: [{ id: "1", slug: "kuchen" }] } });
  recipes.getOne.mockReset().mockResolvedValue({ data: {} });
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  Reflect.deleteProperty(navigator, "serviceWorker");
});

test("the first visit loads everything as soon as the service worker is in control, not before", async () => {
  await openApp();
  expect(recipes.getAll).not.toHaveBeenCalled();

  workers.controller = {};
  workers.dispatchEvent(new Event("controllerchange"));
  await vi.advanceTimersByTimeAsync(3000);
  await flushPromises();
  expect(recipes.getOne).toHaveBeenCalledExactlyOnceWith("kuchen");
  expect(get.mock.calls.map(([url]) => url)).toEqual(expect.arrayContaining(START_ANSWERS.map(path => `/api/${path}`)));
});

test("the photos in the steps come along, drawings and pictures from elsewhere do not (D120)", async () => {
  const pictures = ["/api/media/recipes/1/assets/a.jpg", "/kh-steps/fold-in.svg", "https://example.org/b.jpg"];
  const text = ["Rühren.", ...pictures.map(src => `<img src="${src}"/>`)].join("\n\n");
  recipes.getOne.mockResolvedValue({ data: { recipeInstructions: [{ text: "Ruhen." }, { text }] } });
  const load = vi.fn().mockResolvedValue({});
  vi.stubGlobal("fetch", load);
  workers.controller = {};
  await openApp();
  await flushPromises();
  expect(load.mock.calls).toEqual([["/api/media/recipes/1/assets/a.jpg"]]);
});

test("without service workers (an address without https) nothing is loaded that nothing would keep", async () => {
  Reflect.deleteProperty(navigator, "serviceWorker");
  await openApp();
  expect(recipes.getAll).not.toHaveBeenCalled();
});
