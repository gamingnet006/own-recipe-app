// KH: "Neu in Kochheft" (D69): the cards per version, newest first, and which of them a person has not seen yet.
// Before a release with new functions add its cards here and raise NEWS_VERSION in mealie/kh/onboarding/news.py.
import type { KhAddonFlags } from "./addons";

export interface KhNewsCard {
  /** Name of one of Mealie's icons ($globals.icons). */
  icon: string;
  /** Key of the texts kh.news.<version>.<key>.{title,text}; dots in the version become dashes (v1-3). */
  key: string;
  /** The add-on that has to be on for the card to show. */
  addon?: keyof KhAddonFlags;
  /** Only admins see the card (D83). */
  admin?: boolean;
}

export interface KhNewsVersion {
  version: string;
  /** The version brings a new tour (D109): who has not seen it gets the tour once instead of the cards. */
  tour?: true;
  cards: KhNewsCard[];
}

// Older versions (1.3 to 1.12) left the app with D109; their story is in docs/kh/CHANGELOG.md
export const WHATS_NEW: KhNewsVersion[] = [
  {
    version: "1.21",
    cards: [
      { icon: "potSteam", key: "symbols" },
      { icon: "link", key: "rezeptwelt" },
      { icon: "fileImage", key: "bookphoto" },
    ],
  },
  {
    version: "1.20",
    cards: [
      { icon: "dotsHorizontal", key: "bar" },
      { icon: "user", key: "addedby" },
      { icon: "fileImage", key: "notephoto" },
    ],
  },
  {
    version: "1.19",
    cards: [
      { icon: "qrCode", key: "page", addon: "shareLinks" },
      { icon: "fileImage", key: "photos", addon: "shareLinks" },
    ],
  },
  {
    version: "1.18",
    cards: [
      { icon: "alertOutline", key: "allergens", addon: "allergens" },
      { icon: "cartCheck", key: "offline", addon: "shopping" },
      { icon: "qrCode", key: "qr", addon: "books" },
      { icon: "backupRestore", key: "backuptest", admin: true },
    ],
  },
  {
    version: "1.17",
    cards: [{ icon: "translate", key: "translate" }],
  },
  {
    version: "1.16",
    cards: [
      { icon: "contentPaste", key: "paste" },
      { icon: "microphone", key: "record", addon: "whisper" },
      { icon: "link", key: "recipelink", admin: true },
    ],
  },
  {
    version: "1.15",
    cards: [{ icon: "translate", key: "language", admin: true }],
  },
  {
    version: "1.14",
    tour: true,
    cards: [
      { icon: "help", key: "tour" },
      { icon: "chefHat", key: "cooksize" },
      { icon: "book", key: "printshop", addon: "books" },
      { icon: "import", key: "dishes" },
      { icon: "import", key: "youtube", admin: true },
    ],
  },
  {
    version: "1.13",
    cards: [
      { icon: "robot", key: "readby" },
      { icon: "home", key: "local", admin: true },
    ],
  },
];

/** The texts of a version live under a key without dots, because a dot would nest the JSON. */
export function newsTextKey(version: string, card: KhNewsCard): string {
  return `kh.news.v${version.replace(/\./g, "-")}.${card.key}`;
}

/** Compares "1.10" and "1.9" by number: negative when A is older than B. */
export function compareVersions(a: string, b: string): number {
  const left = a.split(".").map(Number);
  const right = b.split(".").map(Number);
  for (let i = 0; i < Math.max(left.length, right.length); i++) {
    const diff = (left[i] ?? 0) - (right[i] ?? 0);
    if (diff !== 0) return diff;
  }
  return 0;
}

/** LIST without the cards of switched-off add-ons and, unless IS_ADMIN, the admin cards; a version left with no card is
 * dropped. */
export function forAddons(list: KhNewsVersion[], on: KhAddonFlags, isAdmin = false): KhNewsVersion[] {
  return list
    .map(entry => ({
      ...entry,
      cards: entry.cards.filter(card => (!card.addon || on[card.addon]) && (!card.admin || isAdmin)),
    }))
    .filter(entry => entry.cards.length > 0);
}

/** What a person has not seen: the versions newer than NEWS_SEEN (null: all), at most the two newest, newest first,
 * without cards of switched-off add-ons or (for non-admins) admin cards. */
export function unseenNews(newsSeen: string | null, list: KhNewsVersion[], on: KhAddonFlags, isAdmin = false): KhNewsVersion[] {
  const newer = list.filter(entry => newsSeen === null || compareVersions(entry.version, newsSeen) > 0);
  return forAddons(newer, on, isAdmin)
    .sort((a, b) => compareVersions(b.version, a.version))
    .slice(0, 2);
}

/** Whether a version newer than NEWS_SEEN (null: all) brings the tour, which then replaces the cards (D109). Asked of
 * the whole LIST, not of the two newest shown: newer versions must not push the tour out for a new person. */
export function bringsTour(newsSeen: string | null, list: KhNewsVersion[]): boolean {
  return list.some(entry => entry.tour && (newsSeen === null || compareVersions(entry.version, newsSeen) > 0));
}
