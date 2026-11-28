// The collections list page (Cookbooks are "Collections" in Kochheft): which collections it shows, in which order,
// where each one leads, and which ⋮ menu entries a person gets. Free of Vue, so it is testable without it.

export interface CollectionLike {
  id: string;
  name: string;
  slug: string | null;
  position: number;
  householdId: string;
}

export interface CollectionRow {
  id: string;
  name: string;
  to: string;
}

export interface CollectionMenuEntry {
  event: "manage" | "edit" | "delete";
  /** Key of a text (Mealie's or ours) */
  text: string;
  /** Name of one of Mealie's icons ($globals.icons) */
  icon: string;
}

/** The collections to list: ordered by position, and without other households' when the person hides them. */
export function collectionRows(
  collections: CollectionLike[],
  groupSlug: string,
  householdId: string | undefined,
  hideOtherHouseholds: boolean,
): CollectionRow[] {
  return collections
    .filter(collection => !hideOtherHouseholds || collection.householdId === householdId)
    .sort((a, b) => a.position - b.position)
    .map(({ id, name, slug }) => ({ id, name, to: `/g/${groupSlug}/cookbooks/${slug ?? ""}` }));
}

/** The ⋮ menu of the list page ("page" = a single collection's page); the entries change or manage collections, so
 * only people who may do so (ALLOWED) get any. */
export function collectionMenu(kind: "list" | "page", allowed: boolean): CollectionMenuEntry[] {
  if (!allowed) return [];
  return kind === "list"
    ? [{ event: "manage", text: "kh.collections.manage", icon: "cog" }]
    : [
        { event: "edit", text: "general.edit", icon: "edit" },
        { event: "delete", text: "general.delete", icon: "delete" },
      ];
}
