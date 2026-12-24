// KH: the detail sheet of the shopping page: the own note is written back only when it was typed here.
import { config, mount } from "@vue/test-utils";
import { createI18n } from "vue-i18n";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import KhShopSheet from "../components/KhShopSheet.vue";
import de from "../../lang/de-DE.json";

config.global.plugins = []; // the sheet's $t would reach the global test i18n first, which holds Mealie's texts only

const item = (note: string, over = {}) => ({
  id: "i1", checked: false, quantity: 0, unit: null, note, extras: null, position: 1, updatedAt: null,
  food: { id: "f1", name: "Milch" }, recipeReferences: [], ...over,
}) as never;

const sheet = (note: string) => mount(KhShopSheet, {
  props: { item: item(note), units: [], recipes: {}, onHand: false },
  global: {
    plugins: [createVuetify({ components }), createI18n({ legacy: false, locale: "de", messages: { de }, missingWarn: false, fallbackWarn: false })],
    stubs: { VBottomSheet: { template: "<div><slot /></div>" } },
  },
});
const field = (wrapper: ReturnType<typeof sheet>) => wrapper.find<HTMLInputElement>(".v-text-field input");
const done = (wrapper: ReturnType<typeof sheet>) => wrapper.findAll("button").at(-1)!.trigger("click");

describe("the own note", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  test("another person's new note is shown and not written over when the sheet closes", async () => {
    const wrapper = sheet("");
    await wrapper.setProps({ item: item("Bio, fettarm") }); // the list was loaded again
    expect(field(wrapper).element.value).toBe("fettarm");
    await done(wrapper);
    expect(wrapper.emitted("change")).toBeUndefined();
    expect(wrapper.emitted("close")).toHaveLength(1);
  });

  test("what was typed is saved once and stays when the list is loaded again meanwhile", async () => {
    const wrapper = sheet("");
    await field(wrapper).setValue("fettarm");
    await wrapper.setProps({ item: item("Bio") });
    expect(field(wrapper).element.value).toBe("fettarm");
    await vi.advanceTimersByTimeAsync(700);
    expect(wrapper.emitted("change")).toEqual([[item("Bio"), { note: "Bio, fettarm" }]]);
    await wrapper.setProps({ item: item("Bio, fettarm") });
    await done(wrapper);
    expect(wrapper.emitted("change")).toHaveLength(1);
  });

  test("a space at the end stays while the note is saved in between", async () => {
    const wrapper = sheet("");
    await field(wrapper).setValue("die ");
    await vi.advanceTimersByTimeAsync(700);
    await wrapper.setProps({ item: item("die") });
    expect(field(wrapper).element.value).toBe("die ");
  });

  test("a chip's word stays in the field while typing goes on and becomes the chip at the end", async () => {
    const wrapper = sheet("fettarm");
    await field(wrapper).setValue("klein");
    await vi.advanceTimersByTimeAsync(700);
    expect(wrapper.emitted("change")).toBeUndefined();
    await field(wrapper).setValue("kleine Stücke");
    await vi.advanceTimersByTimeAsync(700);
    expect(wrapper.emitted("change")).toEqual([[item("fettarm"), { note: "kleine Stücke" }]]);
    await wrapper.setProps({ item: item("kleine Stücke") });
    await field(wrapper).setValue("klein");
    await done(wrapper);
    expect(wrapper.emitted("change")!.at(-1)).toEqual([item("kleine Stücke"), { note: "klein" }]);
  });

  test("the next item starts with its own note", async () => {
    const wrapper = sheet("fettarm");
    await field(wrapper).setValue("fettarme");
    await done(wrapper);
    await wrapper.setProps({ item: null });
    await wrapper.setProps({ item: item("die große", { id: "i2" }) });
    expect(field(wrapper).element.value).toBe("die große");
  });
});
