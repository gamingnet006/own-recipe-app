// KH: fills the offline cache in the background: after sign-in and whenever the server is back, the household's recipes
// (text, amounts, the one small main photo, the photos of the steps) that are new or changed are loaded once, so they
// open without a network, and with them what the app itself needs to start. The service worker keeps it all, so nothing
// is loaded without one.
import { useEventListener } from "@vueuse/core";
import { KhAmountsApi } from "../lib/api/amounts";
import { KhWishesApi } from "../lib/api/wishes";
import { START_ANSWERS } from "../lib/offline";
import { syncRecipes, weekRanges, type Known, type PrefetchRecipe } from "../lib/offline-prefetch";
import { pictureAttribute, splitPictures } from "../lib/step-pictures";
import { firstDayOfWeek } from "../lib/week-start";
import { readStored, writeStored } from "../lib/shopping-offline";
import { khAddons } from "./use-kh-addons";
import { onKhReconnect, useKhOnline } from "./use-kh-connection";
import { useRequests, useUserApi } from "~/composables/api/api-client";
import { useStaticRoutes } from "~/composables/api";
import { useHouseholdSelf } from "~/composables/use-households";

const KNOWN = "recipes-known";
const START_DELAY_MS = 3000; // let the page the person opened load first

/** Starts the background fill for the signed-in user; call it once from the layout. */
export function useKhOfflineSync(): void {
  const auth = useMealieAuth();
  const online = useKhOnline();
  const api = useUserApi();
  const requests = useRequests();
  const amounts = new KhAmountsApi(requests);
  const wishes = new KhWishesApi(requests);
  const { recipeSmallImage } = useStaticRoutes();
  const { household } = useHouseholdSelf();
  const i18n = useI18n();
  let running = false;

  /** Whether the saved copy of the recipe (its text, amounts and photo) is still in the browser's caches. */
  async function cached(recipe: PrefetchRecipe): Promise<boolean> {
    const urls = [api.recipes.itemRoute(recipe.slug), `/api/kh/amounts/${recipe.id}`];
    if (recipe.image) urls.push(recipeSmallImage(recipe.id, recipe.image));
    return (await Promise.all(urls.map(url => caches.match(url)))).every(Boolean);
  }

  /** Loads one recipe, its amounts, its photo and those of its steps through the service worker, which keeps them. */
  async function load(recipe: PrefetchRecipe): Promise<boolean> {
    const [detail, extra] = await Promise.all([api.recipes.getOne(recipe.slug), amounts.get(recipe.id)]);
    const pictures = (detail.data?.recipeInstructions ?? []).flatMap(step => splitPictures(step.text).pictures);
    const photos = pictures.map(tag => pictureAttribute(tag, "src")).filter(src => src.startsWith("/api/media/"));
    if (recipe.image) photos.push(recipeSmallImage(recipe.id, recipe.image));
    await Promise.all(photos.map(src => fetch(src).catch(() => null)));
    return !!detail.data && !!extra.data;
  }

  /** Loads what the start page, the planner and the wish list open with, so that their first look works offline too. */
  async function loadLists() {
    const first = firstDayOfWeek(household.value?.preferences?.firstDayOfWeek, i18n.locale.value);
    // the start page's default view: newest first, 32 recipes, and the double call it makes on its first load
    const list = (perPage: number) => api.recipes.getAll(1, perPage, { orderBy: "created_at", orderDirection: "desc", orderByNullPosition: "last" });
    const weeks = weekRanges(new Date(), first).map(({ start, end }) =>
      api.mealplans.getAll(1, -1, { start_date: start, end_date: end, include_week_entries: true }));
    await Promise.all([list(32), list(64), wishes.list(), ...weeks]);
  }

  async function run() {
    const userId = auth.user.value?.id;
    // the add-ons are loaded for this user first, so that "offline" switched off by the household is respected
    if (running || !userId || khAddons.userId !== userId || !khAddons.enabled.offline || !online.value) return;
    if (!navigator.serviceWorker?.controller) return; // not yet (the first visit), or never (an address without https)
    running = true;
    try {
      // on the first visit and after a sign-in the app had asked for these before they could be kept
      await Promise.all(START_ANSWERS.map(path => requests.get(`/api/${path}`)));
      const { data } = await api.recipes.getAll(1, -1);
      if (!data) return;
      const known = await syncRecipes(data.items, readStored<Known>(userId, KNOWN, {}), load, () => !online.value, cached);
      writeStored(userId, KNOWN, known);
      await loadLists();
    }
    finally {
      running = false;
    }
  }

  const start = () => setTimeout(() => void run(), START_DELAY_MS);
  onKhReconnect(start);
  useEventListener(navigator.serviceWorker, "controllerchange", start); // the first visit: from now on it keeps things
  watch(() => [auth.user.value?.id, khAddons.userId, khAddons.enabled.offline], start, { immediate: true });
}
