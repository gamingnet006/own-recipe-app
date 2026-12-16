// KH: the line on the review page that names the AI that read a draft and whether the text stayed home (D107).
import { mount } from "@vue/test-utils";
import { createI18n } from "vue-i18n";
import { describe, expect, test } from "vitest";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import KhDraftReadBy from "../components/KhDraftReadBy.vue";
import de from "../../lang/de-DE.json";
import en from "../../lang/en-US.json";

function show(aiModel: string | null, aiLocal: boolean | null) {
  return mount(KhDraftReadBy, {
    props: { aiModel, aiLocal },
    global: { plugins: [createVuetify({ components }), createI18n({ legacy: false, locale: "de", messages: { de, en } })] },
  }).text();
}

describe("KhDraftReadBy", () => {
  test("says where the AI was", () => {
    expect(show("Ollama (llama3.2)", true)).toContain("im Heimnetz: Ollama (llama3.2)");
    expect(show("Gemini (gemini-3.5-flash-lite)", false)).toContain("aus dem Internet: Gemini (gemini-3.5-flash-lite)");
    const older = show("Gemini (gemini-3.5-flash-lite)", null);
    expect(older).toContain("Gemini (gemini-3.5-flash-lite)");
    expect(older).not.toContain("Internet");
  });

  test("shows nothing without AI", () => {
    expect(show(null, null)).toBe("");
  });
});
