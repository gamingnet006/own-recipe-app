// KH: the page behind a share link or a printed code (D115), which opens without a login.
import { computed } from "vue";
import { useLoggedInState } from "~/composables/use-logged-in-state";

/** TOKEN is the link's on that page and "" on every other one. VISITOR: the reader has only the link, so the page leaves
 * out what would end at the login. */
export function useKhShared() {
  const route = useRoute();
  const { isOwnGroup } = useLoggedInState();
  const token = computed(() => route.name === "g-groupSlug-shared-r-id" ? route.params.id as string : "");
  return { token, visitor: computed(() => !!token.value && !isOwnGroup.value) };
}
