// KH: the banner on a draft without steps: shown only with the no_steps warning, the video button only with a source.
import { readFileSync } from "node:fs";
import { mount } from "@vue/test-utils";
import { createI18n } from "vue-i18n";
import { describe, expect, test } from "vitest";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import KhDraftNoSteps from "../components/KhDraftNoSteps.vue";
import de from "../../lang/de-DE.json";
import en from "../../lang/en-US.json";

const warning = (kind: string) => ({ kind, name: "", recipeSlug: null, draftId: null });

function show(props: object) {
  return mount(KhDraftNoSteps, {
    props,
    global: { plugins: [createVuetify({ components }), createI18n({ legacy: false, locale: "de", messages: { de, en } })] },
  });
}

describe("KhDraftNoSteps", () => {
  test("shows with the no_steps warning, with both buttons when a source exists", () => {
    const wrapper = show({ warnings: [warning("no_steps")], sourceUrl: "https://www.youtube.com/watch?v=abc" });
    expect(wrapper.text()).toContain("Keine Anleitung gefunden");
    const video = wrapper.find("a[href='https://www.youtube.com/watch?v=abc']");
    expect(video.text()).toBe("Video ansehen");
    expect(video.attributes("rel")).toContain("noopener");
    expect(wrapper.text()).toContain("Schritte eintragen");
  });

  test("is hidden without the warning", () => {
    expect(show({ warnings: [warning("servings_guessed")], sourceUrl: "https://youtu.be/a" }).text()).toBe("");
  });

  test("has no video button without a source (or with one that is not a web link)", () => {
    expect(show({ warnings: [warning("no_steps")] }).text()).not.toContain("Video ansehen");
    expect(show({ warnings: [warning("no_steps")], sourceUrl: "javascript:alert(1)" }).text()).not.toContain("Video ansehen");
  });

  test("the add button tells the page, which saves and edits at the steps", async () => {
    const wrapper = show({ warnings: [warning("no_steps")] });
    await wrapper.findAll("button").at(-1)!.trigger("click");
    expect(wrapper.emitted("add")).toHaveLength(1);
    // the same flow as "Save and edit" (duplicate check, revert on leaving), with the focus on the steps
    const page = readFileSync("kh/app/pages/g/[groupSlug]/drafts/[id].vue", "utf8");
    expect(page).toContain("@add=\"approve(true, false, 'steps')\"");
    expect(page).toContain("@submit=\"approve(duplicates.edit, true, duplicates.focus)\"");
  });
});
