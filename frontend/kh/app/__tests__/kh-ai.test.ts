// KH: tests for the AI list in the settings (D39): moving a provider up or down, when the own list shows instead of
// Mealie's, the words for each state, and the free keys with their date.
import { expect, test, vi } from "vitest";
import { aiHintKey, firstOrder, moveProvider, newProvider, refreshWatch, sameProviders, saveOrder, statusLabel, testWaiting } from "../composables/use-kh-ai";
import type { KhProviderState } from "../lib/api/ai";
import { FREE_AI_KEYS, FREE_AI_KEYS_DATE, freePlace, GEMINI_MODELS, GEMINI_PRESET, setUpPlaces } from "../lib/free-ai-keys";
import de from "../../lang/de-DE.json";
import en from "../../lang/en-US.json";

/** A tiny i18n: looks a key up in the German texts and fills in {placeholders}. */
function t(key: string, values: Record<string, string> = {}): string {
  const text = key.split(".").reduce<unknown>((node, part) => (node as Record<string, unknown> | undefined)?.[part], de);
  return typeof text === "string" ? text.replace(/\{(\w+)\}/g, (_, name: string) => values[name] ?? "") : key;
}

/** Hours and minutes as in Germany in winter (UTC+1). */
const time = (d: Date) => `${d.getUTCHours() + 1}:${String(d.getUTCMinutes()).padStart(2, "0")}`;

/** Every key path in a nested texts object, sorted. */
function keys(node: object, prefix = ""): string[] {
  return Object.entries(node)
    .flatMap(([key, value]) => (typeof value === "object" ? keys(value, `${prefix}${key}.`) : [`${prefix}${key}`]))
    .sort();
}

function provider(status: string): KhProviderState {
  return { providerId: "a", name: "A", model: "m", position: 0, status, pausedUntil: "2026-11-04T08:00:00Z", supportsImages: null };
}

test("moving up and down, never past the ends", () => {
  expect(moveProvider(["a", "b", "c"], 1, -1)).toEqual(["b", "a", "c"]);
  expect(moveProvider(["a", "b", "c"], 1, 1)).toEqual(["a", "c", "b"]);
  expect(moveProvider(["a", "b", "c"], 0, -1)).toEqual(["a", "b", "c"]);
  expect(moveProvider(["a", "b", "c"], 2, 1)).toEqual(["a", "b", "c"]);
});

test("the own list shows only for the own group's providers", () => {
  expect(sameProviders(["a", "b"], ["b", "a"])).toBe(true);
  expect(sameProviders(["a"], ["c"])).toBe(false);
  expect(sameProviders(["a"], ["a", "c"])).toBe(false);
  expect(sameProviders([], [])).toBe(true);
});

const BEFORE = new Date("2026-11-04T07:00:00Z"); // before the pause in provider() ends
const AFTER = new Date("2026-11-04T08:30:00Z");

test("every state has words", () => {
  for (const status of ["ready", "quota", "key", "model", "unreachable"]) {
    expect(statusLabel(provider(status), t, time, BEFORE)).not.toMatch(/^kh\./);
  }
  expect(statusLabel(provider("quota"), t, time, BEFORE)).toBe("Kontingent leer bis 9:00");
  expect(statusLabel(provider("ready"), t, time, BEFORE)).toBe("bereit");
});

test("a pause that is over reads as ready", () => {
  // the list asks such a provider again; "until 9:00" at half past nine would be wrong
  expect(statusLabel(provider("quota"), t, time, AFTER)).toBe("bereit");
  expect(statusLabel(provider("unreachable"), t, time, AFTER)).toBe("bereit");
  expect(statusLabel(provider("key"), t, time, AFTER)).toBe("Schlüssel ungültig");
});

test("a failed reorder says so and loads the list anew", async () => {
  // e.g. another tab deleted a provider meanwhile: the order then no longer names every provider
  const fresh = [provider("ready")];
  const api = {
    setOrder: vi.fn().mockResolvedValue({ data: null }),
    providers: vi.fn().mockResolvedValue({ data: fresh }),
  };
  const fail = vi.fn();
  expect(await saveOrder(api, ["a"], fail)).toEqual(fresh);
  expect(fail).toHaveBeenCalledOnce();
  api.setOrder.mockResolvedValue({ data: fresh });
  expect(await saveOrder(api, ["a"], fail)).toEqual(fresh);
  expect(fail).toHaveBeenCalledOnce();
});

test("the list reloads for the page's settings, not for the editor's own changes", () => {
  const watcher = refreshWatch();
  const fromPage = { audioProviderId: null };
  expect(watcher.isRefresh(fromPage)).toBe(true);
  const passedUp = watcher.passUp({ audioProviderId: "a" }); // e.g. a new audio provider
  expect(watcher.isRefresh(passedUp)).toBe(false);
  expect(watcher.isRefresh({ ...passedUp })).toBe(true); // the page loaded the settings anew
});

test("the intake hint tells AI not set up from AI down", () => {
  expect(aiHintKey({ available: false, configured: false })).toBe("kh.ai.missing-hint");
  expect(aiHintKey({ available: false, configured: true })).toBe("kh.ai.unavailable-hint");
  expect(aiHintKey({ available: true, configured: true })).toBeNull();
  expect(aiHintKey(null)).toBeNull();
});

test("ten free places with https addresses and a date", () => {
  expect(FREE_AI_KEYS).toHaveLength(9);
  for (const place of FREE_AI_KEYS) {
    expect(place.keyUrl).toMatch(/^https:\/\//);
    expect(place.baseUrl).toMatch(/^https:\/\//);
    expect(place.note.de).not.toBe("");
    expect(place.note.en).not.toBe("");
  }
  expect(new Set(FREE_AI_KEYS.map(place => place.name)).size).toBe(9);
  expect(FREE_AI_KEYS_DATE).toMatch(/^\d{4}-\d{2}-\d{2}$/);
});

test("kh.ai has the same keys in German and English", () => {
  expect(keys(de.kh.ai)).toEqual(keys(en.kh.ai));
});

test("a free key place counts as set up when a provider uses its address, with or without the last slash", () => {
  const done = setUpPlaces([
    "https://generativelanguage.googleapis.com/v1beta/openai", // typed without the slash
    "HTTPS://API.GROQ.COM/openai/v1/",
    null, // a provider without an address (OpenAI's default)
    "not a url",
  ]);
  expect([...done].sort()).toEqual(["Google AI Studio (Gemini)", "Groq"]);
  expect(setUpPlaces([]).size).toBe(0);
});

test("the setup guide finds Gemini's address and names two model IDs, in both languages", () => {
  expect(FREE_AI_KEYS.find(key => key.baseUrl.includes("generativelanguage"))?.baseUrl)
    .toBe("https://generativelanguage.googleapis.com/v1beta/openai/");
  expect(GEMINI_MODELS).toEqual(["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]);
  expect(Object.keys(de.kh.ai.guide)).toEqual(Object.keys(en.kh.ai.guide));
});

test("a provider's address finds its free place, however the address was typed", () => {
  expect(freePlace("https://API.groq.com/openai/v1/")?.name).toBe("Groq");
  expect(freePlace("https://example.com/v1")).toBeUndefined();
  expect(freePlace(null)).toBeUndefined();
});

test("only Cohere and NVIDIA are trial credits, every other place is free", () => {
  expect(FREE_AI_KEYS.filter(place => place.trial).map(place => place.name)).toEqual(["Cohere", "NVIDIA"]);
});

test("the Gemini preset fills everything but the key and brings its reserve", () => {
  expect(GEMINI_PRESET).toEqual({
    name: "Gemini",
    model: "gemini-3.5-flash-lite",
    baseUrl: "https://generativelanguage.googleapis.com/v1beta/openai/",
    reserve: { name: "Gemini Reserve", model: "gemini-3.1-flash-lite" },
  });
  expect(GEMINI_MODELS).toEqual([GEMINI_PRESET.model, GEMINI_PRESET.reserve.model]);
});

test("providers made from the preset are tested once, untested ones only", async () => {
  const row = (providerId: string, name: string, supportsImages: boolean | null) =>
    ({ providerId, name, supportsImages }) as KhProviderState;
  const waiting = new Set(["Gemini", "Gemini Reserve"]);
  const test = vi.fn(async () => {});
  const list = [row("1", "Gemini", null), row("2", "Groq", null), row("3", "Gemini Reserve", true)];
  expect(await testWaiting(list, waiting, test)).toBe(true);
  expect(test.mock.calls).toEqual([["1"]]);
  expect([...waiting]).toEqual(["Gemini Reserve"]);
  expect(await testWaiting(list, waiting, test)).toBe(false);
  expect(test).toHaveBeenCalledTimes(1);
});

test("a local AI goes first, the others keep their order (D107)", () => {
  expect(firstOrder(["a", "b", "c"], "c")).toEqual(["c", "a", "b"]);
  expect(firstOrder(["a", "b"], "a")).toEqual(["a", "b"]);
});

test("the new provider is found by name, not an older one of the same name (D107)", () => {
  const listed = (id: string, name: string) => ({ providerId: id, name } as KhProviderState);
  const list = [listed("old", "Lokale KI"), listed("g", "Gemini")];
  expect(newProvider(list, "Lokale KI", ["old", "g"])).toBeUndefined();
  expect(newProvider([...list, listed("new", "Lokale KI")], "Lokale KI", ["old", "g"])).toBe("new");
});
