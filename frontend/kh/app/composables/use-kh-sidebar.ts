// KH: the side-menu entries a person hid (D58), their simple view switch (D79) and their bar at the bottom (D116) as one
// shared state, loaded once per user like the add-on switches. The menus read khSidebar.hidden, .simple and .bar; nothing
// hidden, simple off and the usual bar (null) until the answer has arrived. The language and the colour the person chose
// (null: none yet) travel with them.
import type { Composer } from "vue-i18n";
import { KhNavigationApi, type KhNavigationChange } from "../lib/api/navigation";
import { asKhAccent, type KhAccent } from "../lib/accent-colours";
import { asKhUnitStyle, khUnitStyle, type KhUnitStyle } from "../lib/unit-style";
import { asKhLocale, type KhLocale } from "../lib/locale";
import { useRequests } from "~/composables/api/api-client";
import { useGlobalI18n } from "~/composables/use-global-i18n";
import { alert } from "~/composables/use-toast";

export const khSidebar = reactive({
  hidden: [] as string[],
  simple: false,
  bar: null as string[] | null,
  locale: null as KhLocale | null,
  accent: null as KhAccent | null,
  userId: null as string | null,
});

// When the last load failed, and for whom: every navigation runs the route guard, and a down server should not be
// asked on each of them.
let failedLoad: { userId: string; at: number } | null = null;
const RETRY_AFTER_FAILURE_MS = 60_000;

// Saves run one after the other, so two quick changes reach the server in the order they were made
let saves: Promise<void> = Promise.resolve();
let newest = 0; // the number of the latest save, to tell whether a finished one is still the one shown

/** Back to nothing hidden, for a signed-out browser or another user. */
export function resetKhSidebar(): void {
  khSidebar.hidden = [];
  khSidebar.simple = false;
  khSidebar.bar = null;
  khSidebar.locale = null;
  khSidebar.accent = null;
  khUnitStyle.value = null;
  khSidebar.userId = null;
  failedLoad = null;
}

/** Loads the person's hidden entries once per user; the next user of the same browser gets their own. A failed load
 * leaves everything shown. Outside a component (a route guard) pass the app's i18n, because the request helper would
 * otherwise call useI18n(). */
export async function loadKhSidebarFor(userId: string, i18n?: Composer): Promise<void> {
  if (khSidebar.userId === userId) return;
  if (failedLoad?.userId === userId && Date.now() - failedLoad.at < RETRY_AFTER_FAILURE_MS) return;
  resetKhSidebar();
  const { data } = await new KhNavigationApi(useRequests(i18n)).get();
  if (data) {
    khSidebar.hidden = data.hidden;
    khSidebar.simple = data.simple;
    khSidebar.bar = data.bar ?? null; // an answer kept for offline use may be older than the bar
    khSidebar.locale = asKhLocale(data.locale);
    khSidebar.accent = asKhAccent(data.accent);
    khUnitStyle.value = asKhUnitStyle(data.units);
    khSidebar.userId = userId;
  }
  else {
    failedLoad = { userId, at: Date.now() };
    console.error("Kochheft: side menu settings not loaded, everything stays shown");
  }
}

/** Takes the new list over at once, so a second change made before the answer builds on it, and stores it; the
 * server's answer replaces it (unless a newer change is already shown). A failure is reported and brings the old
 * list back. */
export function saveKhSidebar(hidden: string[]): Promise<void> {
  const previous = khSidebar.hidden;
  khSidebar.hidden = hidden;
  const mine = ++newest;
  saves = saves.then(async () => {
    const { data } = await new KhNavigationApi(useRequests()).put(hidden);
    const current = mine === newest;
    if (data && current) khSidebar.hidden = data.hidden;
    else if (!data) {
      alert.error(useGlobalI18n().t("events.something-went-wrong"));
      if (current) khSidebar.hidden = previous;
    }
  });
  return saves;
}

/** Stores one changed part with the current list, after the saves before it; a failure is reported and UNDO brings the
 * old value back. */
function store(change: KhNavigationChange, undo: () => void): Promise<void> {
  saves = saves.then(async () => {
    const api = new KhNavigationApi(useRequests());
    const { data } = await api.put(khSidebar.hidden, change);
    if (data) void api.get(); // so that the answer kept for a start without a network (lib/offline.ts) is the new one
    else {
      alert.error(useGlobalI18n().t("events.something-went-wrong"));
      undo();
    }
  });
  return saves;
}

/** Switches the simple view on or off; like the next ones it shows at once. */
export function saveKhSimple(simple: boolean): Promise<void> {
  const previous = khSidebar.simple;
  khSidebar.simple = simple;
  return store({ simple }, () => (khSidebar.simple = previous));
}

/** Keeps what the person put into the bar at the bottom, in this order; an empty list brings the usual bar back. */
export function saveKhBar(bar: string[]): Promise<void> {
  const previous = khSidebar.bar;
  khSidebar.bar = bar.length ? bar : null;
  return store({ bar }, () => (khSidebar.bar = previous));
}

/** Keeps the language the person chose on their account. */
export function saveKhLocale(locale: KhLocale): Promise<void> {
  const previous = khSidebar.locale;
  khSidebar.locale = locale;
  return store({ locale }, () => (khSidebar.locale = previous));
}

/** Keeps the person's own colour on their account (null: follow the installation's). */
export function saveKhAccent(accent: KhAccent | null): Promise<void> {
  const previous = khSidebar.accent;
  khSidebar.accent = accent;
  return store({ accent: accent ?? "installation" }, () => (khSidebar.accent = previous));
}

/** Keeps how the person wants units shown on their account (null: as stored per unit). */
export function saveKhUnitStyle(units: KhUnitStyle | null): Promise<void> {
  const previous = khUnitStyle.value;
  khUnitStyle.value = units;
  return store({ units: units ?? "default" }, () => (khUnitStyle.value = previous));
}
