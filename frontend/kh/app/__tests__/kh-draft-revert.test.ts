// KH: tests for taking back a "Save and edit" approval: leaving the editor or the page without saving reverts the
// draft once, and a save keeps the recipe.
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, expect, test, vi } from "vitest";
import { defineComponent, nextTick, ref } from "vue";
import { useKhDraftRevert } from "../composables/use-kh-draft-revert";

const postMock = vi.hoisted(() => vi.fn());
const pushMock = vi.fn();
const replaceMock = vi.fn();
const DRAFT = "0b6e7c1a-2f3d-4e5f-8a9b-0c1d2e3f4a5b";

vi.mock("~/composables/api/api-client", () => ({ useRequests: () => ({ post: postMock }) }));

beforeEach(() => {
  vi.clearAllMocks();
  postMock.mockResolvedValue({ data: { id: DRAFT } });
  vi.stubGlobal("useRoute", () => ({ query: { edit: "true", khDraft: DRAFT } }));
  vi.stubGlobal("useRouter", () => ({ push: pushMock, replace: replaceMock }));
});

/** A page using the composable; its edit mode, its revert handle and the mounted wrapper. */
function page() {
  const isEditMode = ref(true);
  let revert: ReturnType<typeof useKhDraftRevert> | undefined;
  const wrapper = mount(defineComponent({
    setup() {
      revert = useKhDraftRevert(isEditMode, ref("home"));
      return () => null;
    },
  }));
  return { isEditMode, revert: revert!, wrapper };
}

test("leaving the editor reverts once and opens the draft", async () => {
  const { isEditMode, wrapper } = page();
  isEditMode.value = false;
  await nextTick();
  await flushPromises();
  expect(postMock).toHaveBeenCalledTimes(1);
  expect(postMock.mock.calls[0]![0]).toContain(`${DRAFT}/revert`);
  expect(pushMock).toHaveBeenCalledWith(`/g/home/drafts/${DRAFT}`);
  wrapper.unmount();
  await flushPromises();
  expect(postMock).toHaveBeenCalledTimes(1);
});

test("leaving the page reverts without opening the draft", async () => {
  page().wrapper.unmount();
  await flushPromises();
  expect(postMock).toHaveBeenCalledTimes(1);
  expect(pushMock).not.toHaveBeenCalled();
});

test("after a save nothing is reverted", async () => {
  const { isEditMode, revert, wrapper } = page();
  revert.saved();
  expect(replaceMock).toHaveBeenCalledWith({ query: { edit: "true", khDraft: undefined } });
  isEditMode.value = false;
  await nextTick();
  wrapper.unmount();
  await flushPromises();
  expect(postMock).not.toHaveBeenCalled();
});
