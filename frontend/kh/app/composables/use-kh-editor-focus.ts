// KH: the recipe editor opened from a draft's "Add steps" (?khFocus=steps) starts at the steps: it scrolls there and,
// when the recipe has none, adds an empty step with the cursor in it.
import { nextTick, onMounted } from "vue";

/** Scrolls AREA (the steps) into view; with no steps (STEPCOUNT 0) first adds one and focuses its text field. */
export async function focusSteps(area: () => HTMLElement | null | undefined, stepCount: number, addStep: () => void): Promise<void> {
  if (!stepCount) addStep();
  await nextTick(); // the editor and a new step render first
  area()?.scrollIntoView({ behavior: "smooth", block: "start" });
  if (!stepCount) area()?.querySelector<HTMLElement>("textarea")?.focus();
}

/** Call once in the recipe page; does nothing without ?khFocus=steps. */
export function useKhEditorFocus(area: () => HTMLElement | null | undefined, stepCount: () => number, addStep: () => void) {
  if (useRoute().query.khFocus !== "steps") return;
  onMounted(() => focusSteps(area, stepCount(), addStep));
}
