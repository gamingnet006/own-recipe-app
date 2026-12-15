// KH: the note on a draft the caption reader read without AI (D106): shown only with its warning, the button asks the
// page to let the AI read it again.
import { mount } from "@vue/test-utils";
import { createI18n } from "vue-i18n";
import { describe, expect, test } from "vitest";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import KhDraftNoAi from "../components/KhDraftNoAi.vue";
import de from "../../lang/de-DE.json";
import en from "../../lang/en-US.json";

const warning = (kind: string) => ({ kind, name: "", recipeSlug: null, draftId: null });

function show(kinds: string[]) {
  return mount(KhDraftNoAi, {
    props: { warnings: kinds.map(warning) },
    global: { plugins: [createVuetify({ components }), createI18n({ legacy: false, locale: "de", messages: { de, en } })] },
  });
}

describe("KhDraftNoAi", () => {
  test("shows with the read_without_ai warning and asks for the AI on a click", async () => {
    const wrapper = show(["servings_guessed", "read_without_ai"]);
    expect(wrapper.text()).toContain("Ohne KI gelesen");
    await wrapper.get("button").trigger("click");
    expect(wrapper.emitted("ai")).toHaveLength(1);
  });

  test("is hidden without the warning", () => {
    expect(show(["no_steps"]).text()).toBe("");
  });
});
