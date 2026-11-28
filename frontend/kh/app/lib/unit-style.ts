// KH: how a person wants units shown in recipes: short (EL, g), long (Esslöffel, Gramm) or as stored per unit (null,
// Mealie's own useAbbreviation). The choice lives on the account (use-kh-sidebar.ts) and is mirrored here.
import { ref } from "vue";
import type { KhUnit } from "./amounts";

export type KhUnitStyle = "short" | "long";

/** The signed-in person's choice; null: as stored per unit. */
export const khUnitStyle = ref<KhUnitStyle | null>(null);

/** The value when it is one of the two styles, else null. */
export function asKhUnitStyle(value: string | null | undefined): KhUnitStyle | null {
  return value === "short" || value === "long" ? value : null;
}

/** A unit's text in the chosen style, or null when the style is "as stored" (Mealie's own logic then decides). Short
 * falls back to the name for a unit without abbreviation; plural falls back to the singular form. */
export function khUnitName(unit: KhUnit, plural: boolean): string | null {
  const name = plural ? unit.pluralName || unit.name : unit.name;
  if (khUnitStyle.value === "long") return name || "";
  if (khUnitStyle.value === "short") return (plural ? unit.pluralAbbreviation || unit.abbreviation : unit.abbreviation) || name || "";
  return null;
}
