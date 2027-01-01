// KH: tests for the offline recipes (D42): which addresses are saved, the limits, and the cleanup at sign-out.
import { afterEach, describe, expect, test, vi } from "vitest";
import { pingServer } from "../lib/connection";
import { clearOfflineCaches, OFFLINE, offlineCaching, START_ANSWERS } from "../lib/offline";

const ORIGIN = "https://kueche.example";
const rules = offlineCaching();
type Rule = (typeof rules)[number];
const [openRule, startRule, recipeRule, pagesRule, imageRule, sessionRule] = rules as [Rule, Rule, Rule, Rule, Rule, Rule];
const matches = (rule: (typeof rules)[number], path: string) => (rule.urlPattern as RegExp).test(ORIGIN + path);

afterEach(() => {
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

describe("opening a page", () => {
  const counts = (path: string, mode = "navigate") =>
    (openRule.urlPattern as (arg: object) => boolean)({ url: new URL(ORIGIN + path), request: { mode } });
  const open = () => (openRule.handler as (arg: object) => Promise<unknown>)({ request: "the page" });
  const fromServer = { status: 200 };
  /** The device's store: the shell among the app's files, and what the app's last start got from the server. */
  const stored = (...names: string[]) => {
    const match = vi.fn(async (name: string) => names.includes(name) ? `stored ${name}` : undefined);
    vi.stubGlobal("caches", { match });
    return match;
  };

  test("is for every page of the app, not for the API, the API's docs or what a page loads", () => {
    for (const path of ["/", "/g/home", "/g/home/r/pfannkuchen"]) expect(counts(path)).toBe(true);
    for (const path of ["/api/recipes/x/exports", "/docs"]) expect(counts(path)).toBe(false);
    expect(counts("/g/home/shared/r/t1")).toBe(false); // nothing of a visitor is stored, the app would lose their link
    expect(counts("/_nuxt/app.js", "no-cors")).toBe(false);
  });

  test("asks the server first, so nobody sees an old version", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(fromServer));
    const match = stored("login", "api/app/about");
    expect(await open()).toBe(fromServer);
    expect(match).not.toHaveBeenCalled();
  });

  test("without a network the stored shell of the app opens, whatever its version mark in the cache", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    const match = stored("login", "api/app/about");
    expect(await open()).toBe("stored login");
    expect(match).toHaveBeenCalledWith("login", { ignoreSearch: true });
  });

  test("on a weak network the shell opens after 4 seconds", async () => {
    vi.useFakeTimers();
    vi.stubGlobal("fetch", vi.fn(() => new Promise(() => {})));
    stored("login", "api/app/about");
    const opened = open();
    await vi.advanceTimersByTimeAsync(4000);
    expect(await opened).toBe("stored login");
  });

  test("with nothing to show, e.g. after the sign-out, the browser says itself what is wrong instead of an empty page", async () => {
    const failed = new TypeError("Failed to fetch");
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(failed));
    for (const names of [[], ["login"], ["api/app/about"]]) {
      stored(...names);
      await expect(open()).rejects.toBe(failed);
    }
  });

  test("an error page from the way to the server counts as no connection, one of the server itself does not", async () => {
    for (const status of [502, 530]) { // Cloudflare: Kochheft is off, or the tunnel to it
      const errorPage = { status };
      vi.stubGlobal("fetch", vi.fn().mockResolvedValue(errorPage));
      stored("login", "api/app/about");
      expect(await open()).toBe("stored login");
      stored();
      expect(await open()).toBe(errorPage);
    }
    const own = { status: 500 };
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(own));
    stored("login", "api/app/about");
    expect(await open()).toBe(own);
  });

  test("after that the app's start does not wait for one answer after the other: stored ones come at once, others fail at once", async () => {
    vi.useFakeTimers();
    vi.stubGlobal("khNoAnswerAt", undefined);
    vi.stubGlobal("Response", { error: () => "failed at once" });
    const asks = (path: string) => (startRule.urlPattern as (arg: object) => boolean)({ url: new URL(ORIGIN + path) });
    const answer = (request: string) => (startRule.handler as (arg: object) => Promise<unknown>)({ request });
    const start = [...START_ANSWERS, "kh/onboarding/me"].map(path => `/api/${path}`);
    expect(start.filter(asks)).toEqual([]); // normally the server is asked

    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    stored("login", "api/app/about");
    await open();
    expect(start.filter(asks)).toEqual(start);
    expect(["/api/app/about?ping", "/api/recipes/pfannkuchen", "/api/users/self/favorites"].filter(asks)).toEqual([]);
    expect(await answer("api/app/about")).toBe("stored api/app/about");
    expect(await answer("api/kh/onboarding/me")).toBe("failed at once");

    await vi.advanceTimersByTimeAsync(10_000);
    expect(start.filter(asks)).toEqual([]);

    // a page among the app's files opens without asking the server: there the first saved copy that had to do says so
    const plugin = sessionRule.options!.plugins!.find(entry => "cachedResponseWillBeUsed" in entry)!;
    const used = (cachedResponse?: object) => (plugin.cachedResponseWillBeUsed as (arg: object) => Promise<unknown>)({ cachedResponse });
    expect(await used()).toBeUndefined();
    expect(start.filter(asks)).toEqual([]);
    const copy = { status: 200 };
    expect(await used(copy)).toBe(copy);
    expect(start.filter(asks)).toEqual(start);
  });
});

describe("offlineCaching", () => {
  test("saves one recipe and its amounts, not the list or other parts of a recipe", () => {
    expect(matches(recipeRule, "/api/recipes/pfannkuchen")).toBe(true);
    expect(matches(recipeRule, "/api/kh/amounts/abc")).toBe(true);
    expect(matches(recipeRule, "/api/recipes")).toBe(false);
    expect(matches(recipeRule, "/api/recipes/x/comments")).toBe(false);
    for (const path of ["recipes", "kh/amounts"]) expect(matches(recipeRule, `/api/${path}/shared/t1`)).toBe(false); // a visitor's
  });

  test("saves what the app asks at its start in a cache of its own, so that it starts without a network (D63) and the recipes can never push it out", () => {
    for (const path of ["users/self", "app/about", "app/about/startup-info"]) expect(START_ANSWERS).toContain(path); // nothing shows without them
    for (const path of START_ANSWERS) expect(matches(sessionRule, `/api/${path}`)).toBe(true);
    expect(OFFLINE.session.maxEntries).toBe(START_ANSWERS.length);
    expect(matches(sessionRule, "/api/kh/admin/navigation/abc")).toBe(false);
    expect(matches(sessionRule, "/api/users/self/favorites")).toBe(false);
    expect(matches(sessionRule, "/api/users/abc")).toBe(false);
    expect(matches(recipeRule, "/api/users/self")).toBe(false);
    expect(sessionRule).toMatchObject({ handler: "NetworkFirst", options: { cacheName: "kh-session" } });
    expect(OFFLINE.session.name).not.toBe(OFFLINE.recipes.name);
  });

  test("an error page from the way to the server counts as no answer, so the saved copy shows; the server's own answers count", async () => {
    for (const rule of [recipeRule, pagesRule, sessionRule]) {
      const plugin = rule.options?.plugins?.find(entry => "fetchDidSucceed" in entry);
      const check = (status: number) => (plugin!.fetchDidSucceed as (arg: object) => Promise<unknown>)({ response: { status } });
      for (const status of [200, 404, 500]) expect(await check(status)).toEqual({ status });
      for (const status of [502, 503, 504, 530]) await expect(check(status)).rejects.toThrow(String(status));
    }
  });

  test("never answers the check whether the server is there", async () => {
    const fetcher = vi.fn().mockResolvedValue({ ok: true });
    await pingServer("", fetcher);
    const address = fetcher.mock.calls[0]![0] as string;
    expect([recipeRule, pagesRule, imageRule, sessionRule].filter(rule => matches(rule, address))).toEqual([]);
  });

  test("saves only the one main photo of a recipe, in the small size, and the photos of its steps (D120)", () => {
    expect(matches(imageRule, "/api/media/recipes/1/images/min-original.webp?rnd=1&version=2")).toBe(true);
    expect(matches(imageRule, "/api/media/recipes/1/images/original.webp")).toBe(false); // too big for a phone cache
    expect(matches(imageRule, "/api/media/recipes/1/images/timeline/9/min-original.webp")).toBe(false); // extra photos
    expect(matches(imageRule, "/api/media/users/1/profile.webp")).toBe(false);
    expect(matches(imageRule, "/api/media/recipes/1/assets/file.pdf")).toBe(false);
    expect(matches(imageRule, "/api/media/recipes/1/assets/eigenes-foto-1-1-2027-12-30-05.jpg")).toBe(true);
  });

  test("saves the lists the pages read: recipe lists, the meal plan and the wishes, but not writes' addresses", () => {
    expect(matches(pagesRule, "/api/recipes?page=1&perPage=30")).toBe(true);
    expect(matches(pagesRule, "/api/households/mealplans?start_date=2026-11-23&end_date=2026-11-29")).toBe(true);
    expect(matches(pagesRule, "/api/kh/wishes")).toBe(true);
    expect(matches(pagesRule, "/api/kh/recipes/added-by")).toBe(true); // the names behind the recipes' names
    expect(matches(pagesRule, "/api/kh/wishes/abc/plan")).toBe(false);
    expect(matches(pagesRule, "/api/households/mealplans/random")).toBe(false);
  });

  test("uses the strategies, caches and limits, status 200 only", () => {
    expect(recipeRule).toMatchObject({
      handler: "NetworkFirst",
      options: {
        cacheName: "kh-recipes",
        networkTimeoutSeconds: 4, // weak kitchen Wi-Fi: the saved copy answers after 4 s (v1.1)
        expiration: { maxEntries: OFFLINE.recipes.maxEntries },
        cacheableResponse: { statuses: [200] },
      },
    });
    expect(pagesRule).toMatchObject({ handler: "NetworkFirst", options: { cacheName: "kh-pages" } });
    expect(imageRule).toMatchObject({
      handler: "CacheFirst",
      options: {
        cacheName: "kh-recipe-images",
        // the oldest photos go first when the cap is reached, and everything goes when the device's storage is full
        expiration: { maxEntries: OFFLINE.images.maxEntries, maxAgeSeconds: 30 * 24 * 3600, purgeOnQuotaError: true },
        cacheableResponse: { statuses: [200] },
      },
    });
  });
});

describe("list cache key", () => {
  const keyOf = async (url: string) => {
    const plugin = (pagesRule.options as { plugins: { cacheKeyWillBeUsed: (arg: { request: Request }) => Promise<string> }[] }).plugins[0]!;
    return plugin.cacheKeyWillBeUsed({ request: new Request(ORIGIN + url) });
  };

  test("the start page's list is found again although its random seed changes and its empty filters differ", async () => {
    const first = await keyOf("/api/recipes?page=1&perPage=32&orderBy=created_at&search=&requireAllTags=false&paginationSeed=111&searchSeed=111");
    const second = await keyOf("/api/recipes?orderBy=created_at&perPage=32&page=1&paginationSeed=222&tags=");
    expect(first).toBe(second);
  });

  test("real differences stay different", async () => {
    expect(await keyOf("/api/recipes?page=1&perPage=32")).not.toBe(await keyOf("/api/recipes?page=2&perPage=32"));
    expect(await keyOf("/api/recipes?search=cake")).not.toBe(await keyOf("/api/recipes?search="));
  });
});

describe("clearOfflineCaches", () => {
  test("the caches hold every recipe of a big household (two entries each) without evicting on the first fill", () => {
    expect(OFFLINE.recipes.maxEntries).toBe(2000);
    expect(OFFLINE.images.maxEntries).toBe(1000);
  });

  test("deletes all caches", async () => {
    const remove = vi.fn().mockResolvedValue(true);
    vi.stubGlobal("caches", { delete: remove });
    await clearOfflineCaches();
    expect(remove.mock.calls.map(c => c[0]).sort()).toEqual([OFFLINE.images.name, OFFLINE.pages.name, OFFLINE.recipes.name, OFFLINE.session.name].sort());
  });

  test("a failing cache cannot stop the sign-out", async () => {
    vi.stubGlobal("caches", { delete: vi.fn().mockRejectedValue(new Error("no")) });
    vi.spyOn(console, "warn").mockImplementation(() => {});
    await expect(clearOfflineCaches()).resolves.toBeUndefined();
  });

  test("does nothing without cache storage", async () => {
    vi.stubGlobal("caches", undefined);
    await expect(clearOfflineCaches()).resolves.toBeUndefined();
  });
});
