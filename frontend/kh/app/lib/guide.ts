// KH: the short guide (D109): its sections in order, which of them an add-on switch leaves out, and its address.
import type { KhAddonFlags } from "./addons";

export interface KhGuideSection {
  /** Key of the texts under kh.guide.sections: a title and the lines of the text, one per line break. */
  key: "add" | "find" | "cook" | "shopping" | "week" | "cookbooks" | "share" | "settings" | "help";
  /** Name of one of Mealie's icons ($globals.icons). */
  icon: string;
  /** The add-on that has to be on for the section to show. */
  addon?: keyof KhAddonFlags;
}

export const GUIDE_SECTIONS: KhGuideSection[] = [
  { key: "add", icon: "import" },
  { key: "find", icon: "silverwareForkKnife" },
  { key: "cook", icon: "chefHat" },
  { key: "shopping", icon: "formatListCheck", addon: "shopping" },
  { key: "week", icon: "calendar", addon: "planner" },
  { key: "cookbooks", icon: "book", addon: "books" },
  { key: "share", icon: "shareVariant" },
  { key: "settings", icon: "cog" },
  { key: "help", icon: "alertCircle" },
];

/** The sections to show: those whose add-on is on. */
export function guideSections(on: KhAddonFlags): KhGuideSection[] {
  return GUIDE_SECTIONS.filter(section => !section.addon || on[section.addon]);
}

/** The guide's page in the group GROUP_SLUG. */
export function guidePath(groupSlug: string): string {
  return `/g/${groupSlug}/anleitung`;
}
