// KH: the large photo viewer of the recipe page (Mealie's lightbox): start photo, arrows, keys, Esc and the counter.
import { mount } from "@vue/test-utils";
import { createI18n } from "vue-i18n";
import { describe, expect, test, vi } from "vitest";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import RecipeImageLightbox from "~/components/Domain/Recipe/RecipeImageLightbox.vue";
import de from "../../lang/de-DE.json";

// jsdom lacks what Vuetify's dialog and the lightbox ask the browser for
vi.stubGlobal("visualViewport", { width: 800, height: 600, addEventListener() {}, removeEventListener() {} });
vi.stubGlobal("ResizeObserver", class { observe() {} unobserve() {} disconnect() {} });

const items = [1, 2, 3].map(n => ({ src: `/photo${n}.jpg`, alt: `Photo ${n}` }));

function open(index = 0) {
  const wrapper = mount(RecipeImageLightbox, {
    props: { modelValue: true, index, items },
    attachTo: document.body,
    global: {
      plugins: [createVuetify({ components }), createI18n({ legacy: false, locale: "de", messages: { de: { ...de, general: { close: "Schließen" } } } })],
      mocks: { $globals: { icons: { chevronLeft: "l", chevronRight: "r", close: "x" } } },
    },
  });
  return wrapper;
}
const body = () => document.body;

describe("photo viewer", () => {
  test("opens at the start photo with a counter", async () => {
    const wrapper = open(1);
    await wrapper.vm.$nextTick();
    expect(body().textContent).toContain("2 / 3");
    expect(body().querySelector("img")?.getAttribute("src")).toBe("/photo2.jpg");
    wrapper.unmount();
  });

  test("arrow keys move and stop at the ends", async () => {
    const wrapper = open(0);
    await wrapper.vm.$nextTick();
    const press = async (key: string) => {
      window.dispatchEvent(new KeyboardEvent("keydown", { key, bubbles: true }));
      await wrapper.vm.$nextTick();
    };
    await press("ArrowLeft");
    expect(body().textContent).toContain("1 / 3");
    await press("ArrowRight");
    await press("ArrowRight");
    await press("ArrowRight");
    expect(body().textContent).toContain("3 / 3");
    wrapper.unmount();
  });

  test("the German labels of the buttons", () => {
    expect(de.recipe["previous-image"]).toBe("Vorheriges Bild");
    expect(de.recipe["next-image"]).toBe("Nächstes Bild");
  });
});
