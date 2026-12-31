// KH: the destinations of Kochheft's navigation (D38) in one list. The bar at the bottom on phones, Mealie's
// side menu from 840 px and the More page all read from here, so a destination is added or renamed in one place.
import type { KhAddonFlags } from "../lib/addons";
import { SETUP_PATH } from "../lib/device-setup";
import { WIZARD_PATH } from "../lib/setup-wizard";
import { khAddons } from "./use-kh-addons";
import { khSidebar } from "./use-kh-sidebar";

// The tile shopping page (D60); Mealie's own list pages stay as the classic view
const SHOPPING_PAGE = "/einkauf";
const CLASSIC_SHOPPING = "/shopping-lists";

export type KhNavKey = "recipes" | "intake" | "shopping" | "more" | "mealplan" | "cookbooks" | "finder" | "favorites"
  | "organizers" | "categories" | "tags" | "tools" | "timeline" | "duplicates" | "nutrition" | "tolerance" | "profile" | "data" | "admin" | "about" | "settings" | "system" | "addons" | "wizard" | "switch" | "households" | "profileEdit" | "notifications" | "setup" | "people" | "invite" | "household" | "tagSuggest" | "report" | "reports";

/** The side-menu entries a person may hide (D58), in the menu's order; the server holds the same keys
 * (mealie/kh/navigation/schemas.py). Recipes and More always stay. */
export const HIDEABLE_ENTRIES = ["intake", "shopping", "mealplan", "cookbooks", "finder", "organizers", "timeline"] as const;

/** What a person may put into the bar at the bottom (D116) and how many places it has before More, which always comes
 * last; the server holds the same (mealie/kh/navigation/schemas.py). */
export const BAR_ENTRIES = ["recipes", "intake", "shopping", "mealplan", "favorites", "categories", "tags", "cookbooks", "finder", "timeline", "tools"] as const;
export const BAR_PLACES = 4;

// What the simple view (D79) keeps in the bar and the side menu; the rest stays reachable under More
const SIMPLE_MENU: readonly KhNavKey[] = ["recipes", "shopping", "mealplan", "more"];

export type MoreSection = "plan" | "collection" | "settings" | "help" | "account";

// The planner page (D70, D76: its own tab in the bar)
const PLANNER_PAGE = "/household/mealplan";

export interface KhNavTarget {
  key: KhNavKey;
  to: string;
  /** Name of one of Mealie's icons ($globals.icons) */
  icon: string;
  /** Key of the text, ours or Mealie's */
  title: string;
  children?: KhNavTarget[];
}

type Targets = Record<Exclude<KhNavKey, "organizers">, KhNavTarget>;

/** Every destination, with the group's part of the path filled in. */
function allTargets(groupSlug: string): Targets {
  const group = `/g/${groupSlug}`;
  const target = (key: KhNavKey, to: string, icon: string, title: string): KhNavTarget => ({ key, to, icon, title });
  return {
    recipes: target("recipes", group, "silverwareForkKnife", "general.recipes"),
    intake: target("intake", `${group}/drafts`, "import", "kh.nav.intake"),
    shopping: target("shopping", SHOPPING_PAGE, "formatListCheck", "kh.nav.shopping"),
    more: target("more", `${group}/more`, "dotsHorizontal", "kh.nav.more"),
    mealplan: target("mealplan", `${PLANNER_PAGE}/planner/view`, "calendarMultiselect", "kh.nav.mealplan"),
    cookbooks: target("cookbooks", `${group}/sammlungen`, "book", "kh.collections.title"),
    finder: target("finder", `${group}/recipes/finder`, "search", "kh.nav.finder"),
    favorites: target("favorites", `${group}/favoriten`, "heart", "general.favorites"),
    categories: target("categories", `${group}/recipes/categories`, "categories", "sidebar.categories"),
    tags: target("tags", `${group}/recipes/tags`, "tags", "sidebar.tags"),
    tools: target("tools", `${group}/recipes/tools`, "potSteam", "tool.tools"),
    timeline: target("timeline", `${group}/recipes/timeline`, "timelineText", "recipe.timeline"),
    duplicates: target("duplicates", `${group}/doppelte`, "duplicate", "kh.nav.duplicates"),
    nutrition: target("nutrition", `${group}/naehrwerte`, "foods", "kh.nav.nutrition"),
    tolerance: target("tolerance", `${group}/vertraeglichkeit`, "alertOutline", "kh.nav.tolerance"),
    settings: target("settings", `${group}/einstellungen`, "cog", "kh.nav.settings"),
    profile: target("profile", "/user/profile", "cog", "kh.settings.mealie"), // Mealie's profile hub, for admins only
    profileEdit: target("profileEdit", "/user/profile/edit", "user", "kh.settings.profile-edit"),
    notifications: target("notifications", "/mitteilungen", "bellOutline", "kh.notifications.title"), // D75
    setup: target("setup", SETUP_PATH, "cellphone", "kh.setup.title"), // D68
    people: target("people", "/admin/manage/users", "group", "kh.settings.people"),
    data: target("data", "/group/data", "manageData", "data-pages.data-management"),
    admin: target("admin", "/admin/site-settings", "wrench", "settings.admin-settings"),
    about: target("about", `${group}/ueber`, "informationOutline", "kh.nav.about"),
    system: target("system", `${group}/systempruefung`, "clipboardCheck", "kh.nav.system"),
    addons: target("addons", `${group}/zusatzfunktionen`, "tools", "kh.nav.addons"),
    wizard: target("wizard", WIZARD_PATH, "autoFix", "kh.nav.wizard"), // D83: Mealie's setup wizard, opened again
    // not pages: the settings page opens a dialog for them
    household: target("household", "/household", "household", "kh.settings.household"), // Mealie's household pages
    invite: target("invite", `${group}/more`, "accountPlusOutline", "kh.nav.invite"),
    switch: target("switch", `${group}/more`, "swapHorizontal", "kh.accounts.switch"),
    households: target("households", `${group}/haushalte`, "household", "kh.nav.households"),
    tagSuggest: target("tagSuggest", `${group}/schlagworte`, "tags", "kh.tag-suggest.title"), // KH: for people who organize
    report: target("report", `${group}/fehler-melden`, "alertCircle", "kh.report.title"), // D97: for everyone
    reports: target("reports", `${group}/fehler`, "alertCircle", "kh.report.list-title"), // D97: for admins
  };
}

/** The entries a person can put into the bar at the bottom, with names that fit there; those of a switched-off add-on
 * are missing. ON is the household's add-on switches (D46), by default the shared state; the next functions use it alike. */
export function barChoices(groupSlug: string, on: KhAddonFlags = khAddons.enabled): KhNavTarget[] {
  const all = allTargets(groupSlug);
  all.mealplan = { ...all.mealplan, icon: "calendar", title: "kh.nav.week" };
  all.finder = { ...all.finder, title: "kh.nav.finder-short" };
  return BAR_ENTRIES
    .filter(key => (key !== "shopping" || on.shopping) && (key !== "mealplan" || on.planner))
    .map(key => all[key]);
}

/**
 * The tabs of the bar at the bottom: the ones the person arranged (OWN, D116), else recipes, intake, shopping list and
 * week (the planner, D76), without the intake in the simple view (D79, it is under More); More always comes last. A tab
 * of a switched-off add-on is missing.
 */
export function barTargets(
  groupSlug: string,
  on: KhAddonFlags = khAddons.enabled,
  simple: boolean = khSidebar.simple,
  own: readonly string[] | null = khSidebar.bar,
): KhNavTarget[] {
  const choices = barChoices(groupSlug, on);
  const keys = own ?? ["recipes", ...(simple ? [] : ["intake"]), "shopping", "mealplan"];
  return [...keys.flatMap(key => choices.find(target => target.key === key) ?? []), allTargets(groupSlug).more];
}

/** Mealie's side menu from 840 px: the bar's destinations and More's, with the organizers grouped as in Mealie; More
 * itself comes last, because only there are the add-on pages and the oven, nutrition and clock settings (D51).
 * HIDDEN are the entries the person hid (D58); the simple view (D79) shows only the short list of the bar. */
export function sidebarTargets(
  groupSlug: string,
  on: KhAddonFlags = khAddons.enabled,
  hidden: readonly string[] = khSidebar.hidden,
  simple: boolean = khSidebar.simple,
): KhNavTarget[] {
  const all = allTargets(groupSlug);
  const organizers: KhNavTarget = {
    key: "organizers",
    to: all.categories.to,
    icon: "organizers",
    title: "general.organizers",
    children: [all.categories, all.tags, all.tools],
  };
  return [
    all.recipes,
    all.intake,
    ...(on.shopping ? [all.shopping] : []),
    ...(on.planner ? [all.mealplan] : []),
    all.cookbooks,
    all.finder,
    organizers,
    all.timeline,
    all.more,
  ].filter(target => (simple ? SIMPLE_MENU.includes(target.key) : !hidden.includes(target.key)));
}

/** The entries of the side menu a person can hide or show again, which the add-on switches leave in the menu. */
export function sidebarChoices(groupSlug: string, on: KhAddonFlags = khAddons.enabled): KhNavTarget[] {
  return sidebarTargets(groupSlug, on, [], false).filter(target => HIDEABLE_ENTRIES.some(key => key === target.key));
}

/** What the More page lists (D76): planning, the user's collection, the one row to the settings page and the help
 * pages (the tour, set-up and news rows are dialogs and pages of their own, only Report and About are destinations). An intake or
 * shopping list missing from the side menu (hidden, D58, or left out by the simple view, D79) or from the bar (D116) is
 * listed under planning, and so are the recipes without a tab, so everything stays reachable on every screen. */
export function moreSections(
  groupSlug: string,
  on: KhAddonFlags = khAddons.enabled,
  hidden: readonly string[] = khSidebar.hidden,
  simple: boolean = khSidebar.simple,
  own: readonly string[] | null = khSidebar.bar,
): { plan: KhNavTarget[]; collection: KhNavTarget[]; settings: KhNavTarget[]; help: KhNavTarget[] } {
  const all = allTargets(groupSlug);
  const bar = barTargets(groupSlug, on, simple, own).map(target => target.key);
  const everywhere = (key: KhNavKey) => bar.includes(key) && (simple ? SIMPLE_MENU.includes(key) : !hidden.includes(key));
  return {
    plan: [
      ...(everywhere("recipes") ? [] : [all.recipes]),
      ...(everywhere("intake") ? [] : [all.intake]),
      ...(on.shopping && !everywhere("shopping") ? [all.shopping] : []),
      ...(on.planner ? [all.mealplan] : []),
      all.cookbooks,
      all.finder,
    ],
    collection: [
      all.favorites, all.categories, all.tags, all.tools, all.timeline,
      ...(on.duplicates ? [all.duplicates] : []),
      ...(on.nutrition ? [all.nutrition] : []),
      ...(on.allergens ? [all.tolerance] : []),
    ],
    settings: [all.settings],
    help: [all.report, all.about],
  };
}

/** The order of the More page's sections (D79): the simple view shows planning, settings (the way out of the simple view),
 * help and the account first and folds the collection away behind "Show more"; otherwise all five show in the usual order. */
export function moreLayout(simple: boolean): { first: MoreSection[]; folded: MoreSection[] } {
  return simple
    ? { first: ["plan", "settings", "help", "account"], folded: ["collection"] }
    : { first: ["plan", "collection", "settings", "help", "account"], folded: [] };
}

/** The rows of the settings page's lists (wave 2, one page): "Ich" (me), "Auf diesem Gerät" (device), "Familie &
 * Verwaltung" (family: admins; whoever may manage the household or invite sees those rows) and "Erweitert" (advanced:
 * Mealie's own data management for those who organize, Mealie's profile hub (members, group settings, API tokens) for
 * admins and accounts that manage the group or have "advanced", the administration for admins). The oven, nutrition and
 * timer rows and the dialogs are the page's own; rows of switched-off add-ons are missing. */
export function settingsSections(
  user: {
    canOrganize?: boolean; canInvite?: boolean; canManage?: boolean; canManageHousehold?: boolean; advanced?: boolean;
    admin?: boolean; linked?: boolean;
  },
  groupSlug: string,
  on: KhAddonFlags = khAddons.enabled,
): { me: KhNavTarget[]; device: KhNavTarget[]; family: KhNavTarget[]; advanced: KhNavTarget[] } {
  const all = allTargets(groupSlug);
  const admin = !!user.admin;
  return {
    me: [all.profileEdit, ...(on.allergens ? [all.tolerance] : []), all.notifications, ...(user.linked ? [all.switch] : [])],
    device: [all.setup],
    family: [
      ...(admin ? [all.people] : []),
      ...(admin || user.canManageHousehold ? [all.household] : []),
      ...(admin || user.canInvite ? [all.invite] : []),
      ...(admin || user.canOrganize ? [all.tagSuggest] : []),
      ...(admin ? [all.reports, all.addons, all.households, all.system, all.wizard] : []),
    ],
    advanced: [
      ...(user.canOrganize ? [all.data] : []),
      ...(admin || user.canManage || user.advanced ? [all.profile] : []),
      ...(admin ? [all.admin] : []),
    ],
  };
}

/** The tab of BAR a page belongs to: its own page and those below it; whatever has no tab sits under More, the last one. */
function tabOf(path: string, groupSlug: string, bar: KhNavTarget[]): KhNavTarget {
  const group = `/g/${groupSlug}`;
  const within = (base: string) => path === base || path.startsWith(`${base}/`);
  return bar.find(({ key, to }) => {
    if (key === "recipes") return path === group || path === `${group}/` || path.startsWith(`${group}/r/`);
    if (key === "shopping") return within(to) || within(CLASSIC_SHOPPING);
    return within(key === "mealplan" ? PLANNER_PAGE : to);
  }) ?? bar.at(-1)!;
}

/** The key of the tab a page belongs to, for the bar to mark it. */
export function activeTab(
  path: string,
  groupSlug: string,
  on: KhAddonFlags = khAddons.enabled,
  simple: boolean = khSidebar.simple,
  own: readonly string[] | null = khSidebar.bar,
): KhNavKey {
  return tabOf(path, groupSlug, barTargets(groupSlug, on, simple, own)).key;
}

/**
 * Where the back arrow of a sub-page goes when there is no history (page opened directly), or null when the page gets
 * no arrow: the recipes, where the app opens, the tabs of the bar, More, cook mode, and the recipe view and shared
 * recipes, which bring their own. The fallback is the page of the tab the path belongs to (More for everything under More).
 */
export function backTarget(
  path: string,
  groupSlug: string,
  cook: boolean,
  on: KhAddonFlags = khAddons.enabled,
  simple: boolean = khSidebar.simple,
  own: readonly string[] | null = khSidebar.bar,
): string | null {
  const group = `/g/${groupSlug}`;
  const bar = barTargets(groupSlug, on, simple, own);
  const clean = path.length > 1 ? path.replace(/\/$/, "") : path;
  const recipeView = clean.startsWith(`${group}/r/`) && !clean.startsWith(`${group}/r/create`);
  const topLevel = clean === group || bar.some(target => target.to === clean);
  if (cook || topLevel || recipeView || clean.startsWith(`${group}/shared/`)) return null;
  return tabOf(clean, groupSlug, bar).to;
}

/** Mealie's side menu: open while the screen is wide, also after an iPad is turned to landscape. */
export function useKhSidebar(wide: Ref<boolean>): Ref<boolean> {
  const open = ref(false);
  onMounted(() => {
    open.value = wide.value;
  });
  watch(wide, (value) => {
    open.value = value;
  });
  return open;
}
