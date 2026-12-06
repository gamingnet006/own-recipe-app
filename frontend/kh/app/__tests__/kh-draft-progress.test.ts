// KH: the progress bar of drafts being recognized: percent and time left per stage, and the component's rendering.
import { mount } from "@vue/test-utils";
import { createI18n } from "vue-i18n";
import { describe, expect, test, vi } from "vitest";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import KhDraftProgress from "../components/KhDraftProgress.vue";
import { draftProgress, timeLeftText } from "../lib/draft-progress";
import de from "../../lang/de-DE.json";
import en from "../../lang/en-US.json";

const since = "2026-12-06T12:00:00Z";
const at = (seconds: number) => new Date(new Date(since).getTime() + seconds * 1000);
const until = (seconds: number) => at(seconds).toISOString();

describe("draftProgress", () => {
  test("a draft without a stage is indeterminate", () => {
    expect(draftProgress({}, at(5))).toEqual({ percent: null, stage: null, secondsLeft: null });
    expect(draftProgress({ stage: "recipe", stageSince: null }, at(5)).percent).toBeNull();
  });

  test("a stage with a predicted end moves with time between its bounds", () => {
    const draft = { stage: "transcribing", stageSince: since, stageUntil: until(60) } as const;
    expect(draftProgress(draft, at(0)).percent).toBe(25);
    expect(draftProgress(draft, at(30)).percent).toBe(55);
    expect(draftProgress(draft, at(30)).secondsLeft).toBe(30);
  });

  test("a late stage waits just below its end, and the time left is never negative", () => {
    const draft = { stage: "transcribing", stageSince: since, stageUntil: until(60) } as const;
    expect(draftProgress(draft, at(600)).percent).toBe(84);
    expect(draftProgress(draft, at(600)).secondsLeft).toBe(0);
  });

  test("stages without a predicted end fill slowly inside their range", () => {
    const fetching = draftProgress({ stage: "fetching", stageSince: since }, at(0));
    expect(fetching).toEqual({ percent: 0, stage: "fetching", secondsLeft: null });
    expect(draftProgress({ stage: "sound", stageSince: since }, at(20)).percent).toBe(19);
    const recipe = draftProgress({ stage: "recipe", stageSince: since }, at(3600));
    expect(recipe.percent).toBeGreaterThanOrEqual(85);
    expect(recipe.percent).toBeLessThanOrEqual(95);
  });

  test("the stages follow each other on the bar", () => {
    const start = (stage: "fetching" | "sound" | "transcribing" | "recipe") => draftProgress({ stage, stageSince: since }, at(0)).percent;
    expect([start("fetching"), start("sound"), start("transcribing"), start("recipe")]).toEqual([0, 10, 25, 85]);
  });
});

describe("timeLeftText", () => {
  const t = (key: string, values?: Record<string, number>) => `${key}:${values?.n ?? ""}`;
  test("under a minute and rounded up", () => {
    expect(timeLeftText(0, t)).toBe("kh.drafts.left-less-than-minute:");
    expect(timeLeftText(59, t)).toBe("kh.drafts.left-less-than-minute:");
    expect(timeLeftText(60, t)).toBe("kh.drafts.left-minute:1");
    expect(timeLeftText(61, t)).toBe("kh.drafts.left-minutes:2");
    expect(timeLeftText(310, t)).toBe("kh.drafts.left-minutes:6");
  });
});

function show(locale: "de" | "en", draft: object) {
  return mount(KhDraftProgress, {
    props: { draft },
    global: { plugins: [createVuetify({ components }), createI18n({ legacy: false, locale, messages: { de, en } })] },
  });
}

describe("KhDraftProgress", () => {
  test("shows the stage, the bar and the time left", () => {
    vi.useFakeTimers({ now: at(30) });
    const wrapper = show("de", { stage: "transcribing", stageSince: since, stageUntil: until(150) });
    expect(wrapper.text()).toContain("Ton wird in Text umgewandelt, noch etwa 2 Minuten");
    expect(wrapper.find("[role=progressbar]").attributes("aria-valuenow")).toBe("37");
    wrapper.unmount();
    vi.useRealTimers();
  });

  test("speaks English and says nothing about time where none is predicted", () => {
    vi.useFakeTimers({ now: at(1) });
    const wrapper = show("en", { stage: "recipe", stageSince: since });
    expect(wrapper.text()).toBe("Writing the recipe");
    wrapper.unmount();
    vi.useRealTimers();
  });

  test("a draft without a stage runs indeterminate", () => {
    const wrapper = show("en", {});
    expect(wrapper.text()).toBe(en.kh.drafts.status.working);
    expect(wrapper.find("[role=progressbar]").attributes("aria-valuenow")).toBeUndefined(); // indeterminate has no value
    wrapper.unmount();
  });
});
