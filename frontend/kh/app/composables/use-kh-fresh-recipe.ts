// KH: the recipe an editor starts from (D94). On a slow network a recipe's page shows the copy on the device; saving that
// would undo what somebody else changed since, so the editor asks the server.
import { getCurrentScope } from "vue";
import { slugNow } from "../lib/offline";
import { useUserApi } from "~/composables/api";
import { alert } from "~/composables/use-toast";
import type { RecipeOut } from "~/lib/api/types/recipe";

/** After this long without an answer the person hears that the recipe is on its way. */
const SLOW_MS = 1000;

/** Gives a function that reads the recipe SLUG from the server. Null comes with a message; once the page was left nothing
 * follows at all, or its editor would still open and warn about unsaved changes on the next page. */
export function useKhFreshRecipe() {
  const api = useUserApi();
  const { t } = useI18n();
  const page = getCurrentScope();

  return async function (slug: string): Promise<RecipeOut | null> {
    const slow = setTimeout(() => page?.active && alert.info(t("general.loading-recipe")), SLOW_MS);
    const { data } = await api.recipes.getOne(slugNow(slug));
    clearTimeout(slow);
    if (!page?.active) return new Promise(() => {});
    if (!data) alert.error(t("kh.connection.needs"));
    return data;
  };
}
