// KH: who added which recipe, for the name behind the recipes' names: one answer from the server for all cards, and a new
// one when a card shows a recipe that the answer does not know yet (one just added).
import { useRequests } from "~/composables/api/api-client";

const names = ref<Record<string, string>>({});
const asked = new Set<string>(); // the recipes already asked for, so one without a name does not ask for ever
let running: Promise<void> | null = null;

/** The short name of who added the recipe; "" while it is unknown and where nobody is named. */
export function useKhAddedBy(recipeId: () => string) {
  const requests = useRequests();

  /** Asks the server for all names at once. */
  async function load() {
    const { data } = await requests.get<Record<string, string>>("/api/kh/recipes/added-by");
    if (data) names.value = data;
    else asked.clear(); // the next card asks again
  }

  watch(recipeId, (id) => {
    if (!id || names.value[id] || asked.has(id)) return;
    asked.add(id);
    running ??= load().finally(() => (running = null));
  }, { immediate: true });

  return computed(() => names.value[recipeId()] ?? "");
}
