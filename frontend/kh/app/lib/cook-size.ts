// KH: the type size of cook mode (v1.14), chosen per device: an iPad on the worktop needs larger type than a phone in
// the hand. KhCookStep scales the step's text, title and "Du brauchst" line by COOK_SIZE_SCALE.
import { ref, watch } from "vue";

export type KhCookSize = "normal" | "large" | "xlarge";

const STORAGE_KEY = "kh-cook-size";

/** How much larger than the standard each size makes the step; "normal" keeps the size cook mode always had. */
export const COOK_SIZE_SCALE: Record<KhCookSize, number> = { normal: 1, large: 1.3, xlarge: 1.6 };

/** The STORED text as a size; anything missing or unknown is the standard. */
export function parseCookSize(stored: string | null): KhCookSize {
  return stored === "large" || stored === "xlarge" ? stored : "normal";
}

/** The stored size; a blocked storage counts as the standard. */
function loadSize(): KhCookSize {
  try {
    return parseCookSize(localStorage.getItem(STORAGE_KEY));
  }
  catch {
    return "normal";
  }
}

// The app runs without server rendering, so module state is shared by all users of the setting.
const size = ref<KhCookSize>(loadSize());
watch(size, value => localStorage.setItem(STORAGE_KEY, value), { flush: "sync" });

/** The cook mode type size of this device ("Schrift im Kochmodus"), kept on the device. */
export function useKhCookSize() {
  return size;
}
