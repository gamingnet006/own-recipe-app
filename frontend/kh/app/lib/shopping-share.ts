// KH: the text of the shopping list as it is handed to another app's share sheet (D56).
import { type ShopItem, quantityText } from "./shopping-items";

/** What sharing reads of an item; the server's own text for it (DISPLAY) is empty after a change without network. */
type SharedItem = { display?: string | null; checked?: boolean | null } & Partial<Pick<ShopItem, "quantity" | "unit" | "food" | "note">>;

/** One item as text: the server's, else amount, article and note. */
const lineOf = (item: SharedItem) =>
  item.display || [quantityText({ quantity: item.quantity ?? 0, unit: item.unit }), item.food?.name, item.note].filter(Boolean).join(" ");

/** The items still to buy, one per line and without label headings (another app would take a heading for an item). */
export function shareText(items: SharedItem[]): string {
  return items
    .filter(item => !item.checked)
    .map(lineOf)
    .filter(Boolean)
    .join("\n");
}
