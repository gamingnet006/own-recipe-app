// KH: switches that save themselves at once: quick taps build on each other, a refused one goes back.
import { flushPromises } from "@vue/test-utils";
import { describe, expect, test, vi } from "vitest";
import { switchSaver } from "../lib/switch-saver";

function setup() {
  const shown = ref({ a: false, b: false });
  const answers: ((taken: boolean) => void)[] = [];
  const send = vi.fn((_: { a: boolean; b: boolean }) => new Promise<boolean>((resolve) => { answers.push(resolve); }));
  const save = switchSaver(shown, send);
  const answer = async (taken: boolean) => {
    answers.shift()!(taken);
    await flushPromises();
  };
  return { shown, send, save, answer };
}

describe("switchSaver", () => {
  test("a second tap before the answer keeps the first; one request at a time, the last one carries both", async () => {
    const { shown, send, save, answer } = setup();
    void save({ ...shown.value, a: true });
    void save({ ...shown.value, b: true });
    expect(shown.value).toEqual({ a: true, b: true });
    expect(send).toHaveBeenCalledTimes(1);
    await answer(true);
    expect(send).toHaveBeenLastCalledWith({ a: true, b: true });
    await answer(true);
    expect(shown.value).toEqual({ a: true, b: true });
    expect(send).toHaveBeenCalledTimes(2);
  });

  test("a refused change goes back to what the server last took", async () => {
    const { shown, save, answer } = setup();
    void save({ a: true, b: false });
    await answer(true);
    void save({ a: true, b: true });
    await answer(false);
    expect(shown.value).toEqual({ a: true, b: false });
  });

  test("when the first request fails, the tap made meanwhile is still sent", async () => {
    const { shown, send, save, answer } = setup();
    void save({ ...shown.value, a: true });
    void save({ ...shown.value, b: true });
    await answer(false);
    expect(send).toHaveBeenLastCalledWith({ a: true, b: true });
    await answer(false);
    expect(shown.value).toEqual({ a: false, b: false });
  });
});
