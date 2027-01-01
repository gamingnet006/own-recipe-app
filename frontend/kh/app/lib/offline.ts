// KH: offline recipes (D42): the Workbox caching rules for the recipes, their lists and photos, and the cleanup that
// removes them (and the offline shopping lists, D63) again when someone signs out (a shared device keeps no recipes).
import type { ModuleOptions } from "@vite-pwa/nuxt";
import { clearStored } from "./shopping-offline";

type RuntimeCaching = NonNullable<NonNullable<ModuleOptions["workbox"]>["runtimeCaching"]>[number];

const DAY_SECONDS = 24 * 3600;

/** What the app asks the server at its start (paths below /api/): the installation's colour, the switches, Mealie's own
 * data, the signed-in user and their menus. Without the user nobody is signed in, without Mealie's data nothing shows. */
export const START_ANSWERS = [
  "kh/onboarding/accent", "kh/features", "app/about", "users/self", "kh/addons", "kh/navigation", "app/about/startup-info",
];

/** The caches and their limits. session: the answers above, alone so that no recipe can push them out; recipes: a
 * household's recipes with their amounts, two entries of a few KB each, so 2000 entries serve 1000 recipes; pages: the
 * lists the pages read (recipe lists, who added a recipe, meal plan, wishes); images: each recipe's main photo in the
 * small size, small webp of about 30 to 60 KB, so 1000 of them stay near 30 to 60 MB, and the few photos of its steps
 * (D120, some 300 KB each); the oldest go first. A recipe waits 4 s for the network before the saved copy answers, so
 * weak Wi-Fi does not leave the page empty. */
export const OFFLINE = {
  session: { name: "kh-session", maxEntries: START_ANSWERS.length },
  recipes: { name: "kh-recipes", maxEntries: 2000, networkTimeoutSeconds: 4 },
  pages: { name: "kh-pages", maxEntries: 60 },
  images: { name: "kh-recipe-images", maxEntries: 1000, maxAgeSeconds: 30 * DAY_SECONDS },
};

/** Gives list requests one address in the cache: the random seeds, empty filters and "false" switches the recipe lists
 * add on every call are left out and the rest is sorted, so the start page's list is found again offline. An arrow
 * function with no outside names, because Workbox writes it into the service worker file as text. */
const listKeyPlugin = {
  cacheKeyWillBeUsed: async ({ request }: { request: Request }) => {
    const url = new URL(request.url);
    ["paginationSeed", "searchSeed"].forEach(name => url.searchParams.delete(name));
    [...url.searchParams].forEach(([name, value]) => {
      if (value === "" || value === "false") url.searchParams.delete(name);
    });
    url.searchParams.sort();
    return url.href;
  },
};

/** The service worker's own note for the rule of the app's start: when the server last gave no answer. */
type Note = { khNoAnswerAt?: number };

/** What counts as no answer, as in noAnswer() of the shopping list: besides a failed request an error page from the way
 * to the server (502 to 504, and Cloudflare's 520 to 530), so the saved copy shows then too. Whenever a saved copy had to
 * do, that is noted. */
const noAnswerPlugin = {
  fetchDidSucceed: async ({ response }: { response: Response }) => {
    if (response.status > 500) throw new Error(`No answer from the server, only an error page (${response.status})`);
    return response;
  },
  cachedResponseWillBeUsed: async ({ cachedResponse }: { cachedResponse?: Response }) => {
    if (cachedResponse) (globalThis as Note).khNoAnswerAt = Date.now();
    return cachedResponse;
  },
};

/** SLUG for reading a recipe past the copy on the device: an address with a query is in none of the rules below. For
 * whoever saves the recipe afterwards. */
export const slugNow = (slug: string): string => `${slug}?now`;

/** The caching rules for Mealie's service worker. Workbox tests a RegExp against the whole address and writes the
 * rules into the service worker file as text, so they are unanchored RegExp values and functions that use no variable of
 * this file. Only GET (Workbox's default) and status 200 are stored. */
export function offlineCaching(): RuntimeCaching[] {
  return [
    {
      // A page of the app: always fresh from the server; without an answer, or after 4 s on a weak network, the app's empty
      // shell opens and shows the page itself. Every prerendered page is that shell, and the one stored with the app's
      // files fits them; "login" stands for all, because Mealie leaves "/" out of the stored files. Without the answers
      // of the last start (signed out, or the add-on is off) the app would stay empty: then the browser says what is wrong.
      // So it does for a visitor's share link: nothing of a visitor is stored, and the app would lead away from the link.
      urlPattern: ({ request, url }) => request.mode === "navigate" && !/^\/(?:api|docs)|\/shared\/r\//.test(url.pathname),
      handler: async ({ request }) => {
        const answer = fetch(request);
        const tooLate = new Promise<undefined>(resolve => setTimeout(resolve, 4000));
        const page = await Promise.race([answer, tooLate]).catch(() => undefined);
        if (page && page.status <= 500) return page; // above: see noAnswerPlugin
        (globalThis as Note).khNoAnswerAt = Date.now();
        const canStart = await caches.match("api/app/about");
        return (canStart && await caches.match("login", { ignoreSearch: true })) ?? answer;
      },
    },
    {
      // The app asks for its START_ANSWERS (and the person's first steps) one after the other. Waiting 4 s for each would
      // leave the screen empty for half a minute, so for 10 s after the server gave no answer they come from the device
      // at once, or fail at once. (The first of them waits where the page itself is among the app's files, like /einkauf.)
      urlPattern: ({ url }) => Date.now() - ((globalThis as Note).khNoAnswerAt ?? 0) < 10_000
        && /\/api\/(?:users\/self|kh\/(?:navigation|features|addons|onboarding\/(?:me|accent))|app\/about(?:\/startup-info)?)$/.test(url.href),
      handler: async ({ request }) => (await caches.match(request)) ?? Response.error(),
    },
    {
      // One recipe and its amounts: the network wins, the saved copy answers when there is none.
      urlPattern: /\/api\/(?:recipes|kh\/amounts)\/[^/?]+$/,
      handler: "NetworkFirst",
      options: {
        cacheName: OFFLINE.recipes.name,
        networkTimeoutSeconds: OFFLINE.recipes.networkTimeoutSeconds,
        expiration: { maxEntries: OFFLINE.recipes.maxEntries },
        plugins: [noAnswerPlugin],
        cacheableResponse: { statuses: [200] },
      },
    },
    {
      // What the list pages, the week and the wish list read; every variant a person opened (filters, weeks) is kept.
      urlPattern: /\/api\/(?:recipes\?|households\/mealplans\?|kh\/(?:wishes|recipes\/added-by)$)/,
      handler: "NetworkFirst",
      options: {
        cacheName: OFFLINE.pages.name,
        networkTimeoutSeconds: OFFLINE.recipes.networkTimeoutSeconds,
        expiration: { maxEntries: OFFLINE.pages.maxEntries },
        plugins: [listKeyPlugin, noAnswerPlugin],
        cacheableResponse: { statuses: [200] },
      },
    },
    {
      // The recipe's main photo in the small size (min-original; not the big original, not the timeline's extra photos)
      // and the photos of its steps (D120). A photo never changes under its address (the version or the time it was added
      // is in it), so the saved one is used first.
      urlPattern: /\/api\/media\/recipes\/[^/]+\/(?:images\/min-original\.webp|assets\/[^/]+\.(?:jpe?g|png|webp|gif)$)/,
      handler: "CacheFirst",
      options: {
        cacheName: OFFLINE.images.name,
        expiration: { maxEntries: OFFLINE.images.maxEntries, maxAgeSeconds: OFFLINE.images.maxAgeSeconds, purgeOnQuotaError: true },
        cacheableResponse: { statuses: [200] },
      },
    },
    {
      // What the app asks at its start, in a cache of its own that the recipes cannot fill up (D63, D116).
      urlPattern: new RegExp(`/api/(?:${START_ANSWERS.join("|")})$`),
      handler: "NetworkFirst",
      options: {
        cacheName: OFFLINE.session.name,
        networkTimeoutSeconds: OFFLINE.recipes.networkTimeoutSeconds,
        expiration: { maxEntries: OFFLINE.session.maxEntries },
        plugins: [noAnswerPlugin],
        cacheableResponse: { statuses: [200] },
      },
    },
  ];
}

/** Deletes all offline caches and what the shopping page kept for offline use (D63); does nothing more where the
 * browser has no cache storage. A failure is only logged, so it can never stop a sign-out. */
export async function clearOfflineCaches(): Promise<void> {
  clearStored();
  if (typeof caches === "undefined") return;
  try {
    await Promise.all(Object.values(OFFLINE).map(cache => caches.delete(cache.name)));
  }
  catch (error) {
    console.warn("Could not clear the offline recipes:", error);
  }
}
