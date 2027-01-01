// KH: the pictures of a cooking step (D120). They stand in the step's text as <img>, the way Mealie stores them, so
// export, backup and share pages carry them. This file takes them out for the text field, puts them back behind the
// words and shows them above or below the words. No requests.
import { useLocalStorage } from "@vueuse/core";
import type { RecipeOut } from "~/lib/api/types/recipe";

/** The folder of Kochheft's own drawings (frontend/kh/public/kh-steps). The path stands in saved recipes: it stays. */
export const DRAWING_FOLDER = "/kh-steps/";

/** Where this device shows the pictures of a step ("Bilder in den Schritten"); anything but "above" counts as below. */
export const picturePlace = useLocalStorage<"above" | "below">("kh-step-pictures", "below");

const TAG = "<img\\b[^>]*>";
const ROW = `${TAG}(?:\\s*${TAG})*`;
const BEHIND = new RegExp(`(?:\\n\\n)?(${ROW})\\s*$`, "i");
const BEFORE = new RegExp(`^\\s*(${ROW})(?:\\n\\n)?`, "i");
const ANYWHERE = new RegExp(`!\\[[^\\]]*\\](?:\\([^)]*\\)|\\[[^\\]]*\\])|${TAG}`, "gi");

/** TEXT as its words and the tags of the pictures behind or before them; a picture amid the words stays with them.
 * Takes off exactly the blank line joinPictures adds, so what somebody types at the end of the words survives. */
export function splitPictures(text: string): { words: string; pictures: string[] } {
  const tags = (row?: string) => row?.match(new RegExp(TAG, "gi")) ?? [];
  const behind = BEHIND.exec(text);
  const rest = behind ? text.slice(0, behind.index) : text;
  const before = BEFORE.exec(rest);
  return { words: before ? rest.slice(before[0].length) : rest, pictures: [...tags(before?.[1]), ...tags(behind?.[1])] };
}

/** The step's text from its WORDS and the tags of its PICTURES, which stand behind the words. */
export function joinPictures(words: string, pictures: string[]): string {
  return [...(words ? [words] : []), ...pictures].join("\n\n");
}

/** The step's TEXT with the picture TAG behind its others, each picture once. */
export function withPicture(text: string, tag: string): string {
  const { words, pictures } = splitPictures(text);
  return joinPictures(words, [...new Set([...pictures, tag])]);
}

/** The step's TEXT without the picture TAG. */
export function withoutPicture(text: string, tag: string): string {
  const { words, pictures } = splitPictures(text);
  return joinPictures(words, pictures.filter(picture => picture !== tag));
}

/** The text of two steps made one: both words, then the pictures of both. */
export function mergedText(first: string, second: string): string {
  const { words, pictures } = splitPictures(second);
  return pictures.reduce(withPicture, joinPictures(`${splitPictures(first).words} ${words}`, splitPictures(first).pictures));
}

/** The tag of an own photo at SRC, as Mealie writes it. */
export const photoTag = (src: string) => `<img src="${src}" height="100%" width="100%"/>`;

/** TEXT without any picture, for messages and files, where a tag would stand as code. */
export function withoutPictures(text: string): string {
  return text.replace(ANYWHERE, "");
}

/** TEXT without its photos; Kochheft's own drawings stay. */
export function withoutPhotos(text: string): string {
  return text.replace(ANYWHERE, picture => (isDrawing(picture) ? picture : ""));
}

/** The value of attribute NAME of a picture's TAG, still escaped as it stands there; "" without one. */
export function pictureAttribute(tag: string, name: "src" | "alt" | "title"): string {
  return new RegExp(`\\s${name}="([^"]*)"`, "i").exec(tag)?.[1] ?? "";
}

/** Whether the picture TAG is one of Kochheft's own drawings, not a photo. */
export const isDrawing = (tag: string) => pictureAttribute(tag, "src").startsWith(DRAWING_FOLDER);

/** A picture's TAG as the views show it: a drawing in a frame with its name and its tip, a photo as it is. */
function framed(tag: string): string {
  if (!isDrawing(tag)) return tag;
  return `<div class="kh-drawing">${tag}<b>${pictureAttribute(tag, "alt")}</b><span>${pictureAttribute(tag, "title")}</span></div>`;
}

/** The step's words as HTML or markdown with its PICTURES above or below them, as this device wants. */
export function withPictures(html: string, pictures: string[]): string {
  if (!pictures.length) return html;
  const row = `<div class="kh-pictures">${pictures.map(framed).join("")}</div>`;
  return (picturePlace.value === "above" ? [row, html] : [html, row]).filter(Boolean).join("\n\n");
}

/** The icon a photo added at a step gets in Mealie's list of the recipe's files. Pictures are listed without their icon, so
 * nobody sees it; it tells such a photo from a file somebody attached to the recipe. */
export const STEP_PHOTO = "kh-step-photo";

/** The files of RECIPE without the step photos that OLDTEXT showed and nothing in RECIPE shows any more: a photo taken
 * off a step takes its file along, since hardly anybody sees the list of files. */
export function keptAssets(recipe: RecipeOut, oldText: string): NonNullable<RecipeOut["assets"]> {
  const now = JSON.stringify(recipe); // every text of the recipe; the list of files holds names only, no paths
  const path = (fileName?: string | null) => `/assets/${fileName}`;
  return (recipe.assets ?? []).filter(({ fileName, icon }) =>
    icon !== STEP_PHOTO || !oldText.includes(path(fileName)) || now.includes(path(fileName)));
}
