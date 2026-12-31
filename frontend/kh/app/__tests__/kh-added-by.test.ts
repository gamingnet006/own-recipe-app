// KH: the name behind a recipe's name: one request for all cards, asked again for a recipe the answer does not know yet
// (one just added) and after a failure, and nothing where nobody is named. The server is a fake.
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, test, vi } from "vitest";
import { i18n } from "~/tests/setup";
import de from "../../lang/de-DE.json";

const get = vi.hoisted(() => vi.fn());
vi.mock("~/composables/api/api-client", () => ({ useRequests: () => ({ get }) }));
i18n.global.mergeLocaleMessage("en-US", de);

/** A page with one card per recipe id. */
async function cards(...ids: string[]) {
  const { default: KhAddedBy } = await import("../components/KhAddedBy.vue");
  const wrappers = ids.map(recipeId => mount(KhAddedBy, { props: { recipeId } }));
  await flushPromises();
  return wrappers.map(wrapper => wrapper.text());
}

beforeEach(() => {
  vi.resetModules(); // the answer is shared by the whole app, so each test starts a new one
  get.mockReset();
});

describe("KhAddedBy", () => {
  test("all cards share one answer", async () => {
    get.mockResolvedValue({ data: { r1: "Anna", r2: "Bernd" } });
    expect(await cards("r1", "r2")).toEqual(["(Anna)", "(Bernd)"]);
    expect(get).toHaveBeenCalledExactlyOnceWith("/api/kh/recipes/added-by");
  });

  test("a recipe the answer does not know yet is asked for once", async () => {
    get.mockResolvedValue({ data: { r1: "Anna" } });
    await cards("r1");
    get.mockResolvedValue({ data: { r1: "Anna", r2: "Bernd" } });
    expect(await cards("r1", "r2", "r3")).toEqual(["(Anna)", "(Bernd)", ""]);
    expect(await cards("r3")).toEqual([""]);
    expect(get).toHaveBeenCalledTimes(2);
  });

  test("after a failure the next card asks again", async () => {
    get.mockResolvedValue({ data: null, error: {} });
    expect(await cards("r1")).toEqual([""]);
    get.mockResolvedValue({ data: { r1: "Anna" } });
    expect(await cards("r1")).toEqual(["(Anna)"]);
  });

  test("a card without a recipe asks nothing", async () => {
    expect(await cards("")).toEqual([""]);
    expect(get).not.toHaveBeenCalled();
  });
});
