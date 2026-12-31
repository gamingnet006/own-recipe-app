// KH: the scroll bar beside the lists of categories and tags: how long and where its handle is, gone when everything
// fits, and the list follows the finger. The sizes are set by hand, because the test page has no layout.
import { mount } from "@vue/test-utils";
import { expect, test } from "vitest";
import { nextTick } from "vue";
import KhScrollbar from "../components/KhScrollbar.vue";

/** A list of CONTENT px in a window of 300 px, with the bar beside it like in Vuetify's menus. */
async function setup(content: number) {
  const wrapper = mount({ components: { KhScrollbar }, template: "<div class='v-sheet'><div class='v-list' /><footer><KhScrollbar /></footer></div>" });
  const list = wrapper.find(".v-list").element as HTMLElement;
  Object.defineProperties(list, { clientHeight: { value: 300 }, scrollHeight: { value: content } });
  const bar = wrapper.find(".kh-scrollbar");
  let held = false;
  Object.assign(bar.element, {
    getBoundingClientRect: () => ({ top: 100, height: 300 }),
    setPointerCapture: () => (held = true),
    hasPointerCapture: () => held,
  });
  await nextTick();
  await wrapper.find(".v-list").trigger("scroll");
  const handle = () => (wrapper.find(".kh-scrollbar__handle").element as HTMLElement).style;
  const finger = (type: string, clientY: number) => bar.element.dispatchEvent(new MouseEvent(type, { clientY }));
  return { wrapper, list, bar, handle, finger };
}

test("the handle shows which part of the list is in view", async () => {
  const { wrapper, list, handle } = await setup(1200);
  expect([handle().height, handle().top]).toEqual(["25%", "0%"]);
  list.scrollTop = 900; // the end
  await wrapper.find(".v-list").trigger("scroll");
  expect(handle().top).toBe("75%");
});

test("no bar when the whole list fits", async () => {
  const { bar } = await setup(300);
  expect((bar.element as HTMLElement).style.display).toBe("none");
});

test("in a very long list the handle stays large enough to hold and still reaches the end", async () => {
  const { wrapper, list, handle } = await setup(30000);
  list.scrollTop = 29700;
  await wrapper.find(".v-list").trigger("scroll");
  expect([handle().height, handle().top]).toEqual(["12%", "88%"]);
});

test("dragging the handle moves the list, from where the finger holds it", async () => {
  const { list, finger } = await setup(1200);
  finger("pointermove", 300); // only passing by
  expect(list.scrollTop).toBe(0);
  finger("pointerdown", 110);
  expect(list.scrollTop).toBe(0);
  finger("pointermove", 110 + 225); // the 225 px the handle can travel
  expect(list.scrollTop).toBe(900);
});

test("a tap beside the handle brings the handle there", async () => {
  const { list, finger } = await setup(1200);
  finger("pointerdown", 100 + 150);
  expect(list.scrollTop).toBe(450); // the middle of the list
});
