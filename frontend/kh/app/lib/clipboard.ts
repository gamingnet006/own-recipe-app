// KH: what the intake's paste buttons may read from the clipboard: text (link and text field) and a copied picture
// (photos). Copied files (PDF, ZIP) never reach a web page, so the file source has no paste button.

/** Whether this browser lets the page read text, or pictures, from the clipboard (only over https). */
export function canPaste(kind: "text" | "image"): boolean {
  const clipboard = typeof navigator === "undefined" ? undefined : navigator.clipboard;
  return typeof (kind === "text" ? clipboard?.readText : clipboard?.read) === "function";
}

/** The first picture on the clipboard as a file, null when there is none. Throws when the browser or the person
 * refuses, so the caller can tell that apart from an empty clipboard. */
export async function clipboardImage(): Promise<File | null> {
  for (const item of await navigator.clipboard.read()) {
    const type = item.types.find(name => name.startsWith("image/"));
    if (type) return new File([await item.getType(type)], `clipboard.${type.slice("image/".length)}`, { type });
  }
  return null;
}
