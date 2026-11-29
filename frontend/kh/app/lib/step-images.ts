// KH: photos inside a step text (markdown images) open in Mealie's lightbox; this finds the photo that was tapped.
import type { LightboxItem } from "~/composables/recipe-page/use-recipe-lightbox-items";

/** The step's photos and the place of the tapped one, or null when TARGET is not a photo inside ROOT. */
export function stepPhotoTap(target: EventTarget | null, root: HTMLElement): { items: LightboxItem[]; index: number } | null {
  if (!(target instanceof HTMLImageElement) || !root.contains(target)) return null;
  const images = [...root.querySelectorAll("img")];
  return { items: images.map(img => ({ src: img.getAttribute("src") ?? "", alt: img.alt || undefined })), index: images.indexOf(target) };
}
