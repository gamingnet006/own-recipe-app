// KH: "Save and edit" on a draft opens the recipe in the editor with ?khDraft=<id>; leaving that editor without saving
// (cancel, close, or going elsewhere) takes the approval back: the recipe is deleted and the draft is ready again.
import { onBeforeUnmount, watch, type Ref } from "vue";
import { useRequests } from "~/composables/api/api-client";
import { KhDraftsApi } from "../lib/api/drafts";
import { draftFlag } from "../lib/draft-edit";

/** Call once in the recipe page; `saved()` after a successful save keeps the recipe. */
export function useKhDraftRevert(isEditMode: Ref<boolean>, groupSlug: Ref<string>) {
  const route = useRoute();
  const router = useRouter();
  const api = new KhDraftsApi(useRequests()); // made here: the request client needs the setup context
  let draftId = draftFlag(route.query);

  /** Takes the approval back once; OPEN also goes to the draft's review page. A refusal (the recipe changed) keeps it. */
  async function revert(open: boolean) {
    const id = draftId;
    if (!id) return;
    draftId = null;
    const { data } = await api.revert(id);
    if (data && open) router.push(`/g/${groupSlug.value}/drafts/${id}`);
  }

  watch(isEditMode, (editing) => {
    if (!editing) revert(true);
  });
  onBeforeUnmount(() => revert(false));

  return {
    /** The recipe was saved: it stays a recipe. */
    saved() {
      if (!draftId) return;
      draftId = null;
      router.replace({ query: { ...route.query, khDraft: undefined } });
    },
  };
}
