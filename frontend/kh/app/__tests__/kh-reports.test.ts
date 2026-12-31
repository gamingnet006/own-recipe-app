// KH: tests for reporting problems (D97): the report as text to copy, the form filled in from a red hint, the list's
// "none" and the two destinations in the navigation.
import { flushPromises, mount } from "@vue/test-utils";
import { describe, expect, test, vi } from "vitest";
import { moreSections, settingsSections } from "../composables/use-kh-navigation";
import type { KhReport } from "../lib/api/reports";
import { githubIssueUrl, reportAsText, reportLink, reportPrefill } from "../lib/reports";
import KhReportList from "../pages/g/[groupSlug]/fehler.vue";
import mealieTexts from "~/lang/messages/en-US.json";
import { i18n } from "~/tests/setup";
import khTexts from "../../lang/en-US.json";

const getMock = vi.hoisted(() => vi.fn());
vi.mock("~/composables/api/api-client", () => ({ useRequests: () => ({ get: getMock }) }));
i18n.global.mergeLocaleMessage("en-US", khTexts);
vi.stubGlobal("definePageMeta", () => {});
vi.stubGlobal("useSeoMeta", () => {});
vi.stubGlobal("useNuxtApp", () => ({ $globals: { icons: {} }, $khFeatures: { sourceUrl: "" } }));

const report: KhReport = {
  id: "r1", kind: "bug", reporter: "Anna", text: "Der Timer klingelt nicht.", page: "/g/home/r/kuchen", version: "v1.8",
  device: "iPhone Safari", hasPhoto: true, done: false, createdAt: "2026-11-29T12:05:00",
};
const t = (key: string, values?: Record<string, string>) => `${key}${values ? JSON.stringify(values) : ""}`;

describe("reportAsText", () => {
  test("holds who, when, where, version, device and the text", () => {
    const text = reportAsText(report, t, () => "29.11. 13:05");
    expect(text).toContain("Anna");
    expect(text).toContain("29.11. 13:05");
    expect(text).toContain("/g/home/r/kuchen");
    expect(text).toContain("v1.8");
    expect(text).toContain("iPhone Safari");
    expect(text.endsWith("Der Timer klingelt nicht.")).toBe(true);
  });

  test("leaves out a missing page", () => {
    expect(reportAsText({ ...report, page: null }, t, () => "")).not.toContain("kh.report.page");
  });
});

describe("the list", () => {
  /** What the page says after the server's ANSWER. */
  async function textFor(answer: object) {
    getMock.mockResolvedValue(answer);
    const stubs = { VContainer: { template: "<div><slot /></div>" }, BasePageTitle: true, KhDevReportDialog: true };
    const wrapper = mount(KhReportList, { global: { stubs } });
    await flushPromises();
    return wrapper.text();
  }

  test("says that there are none only when the server said so", async () => {
    expect(await textFor({ data: [] })).toBe(khTexts.kh.report.none);
    expect(await textFor({ data: null, error: new Error("Network Error") })).toBe(mealieTexts.events["something-went-wrong"]);
  });
});

describe("reportPrefill", () => {
  test("a red hint fills in its message and the page it came from", () => {
    expect(reportPrefill({ msg: "Speichern hat nicht geklappt.", from: "/g/home/drafts" }, t)).toEqual({
      text: `kh.report.from-hint${JSON.stringify({ message: "Speichern hat nicht geklappt." })}\n\n`,
      page: "/g/home/drafts",
    });
  });

  test("without a hint the form starts empty, and odd query values are ignored", () => {
    expect(reportPrefill({}, t)).toEqual({ text: "", page: "" });
    expect(reportPrefill({ msg: ["a", "b"], from: "https://example.com" }, t)).toEqual({ text: "", page: "" });
  });
});

describe("reportLink", () => {
  test("leads to the form with the hint and the page", () => {
    expect(reportLink("home", "Fehler & Co", "/g/home/drafts")).toBe("/g/home/fehler-melden?msg=Fehler+%26+Co&from=%2Fg%2Fhome%2Fdrafts");
  });

  test("not when signed out or on the form itself", () => {
    expect(reportLink(undefined, "x", "/login")).toBeNull();
    expect(reportLink("home", "x", "/g/home/fehler-melden")).toBeNull();
  });
});

describe("githubIssueUrl", () => {
  const source = "https://github.com/gamingnet006/own-recipe-app";
  const params = (url: string | null) => new URL(url ?? "https://x").searchParams;

  test("a problem opens the bug form with exactly the given fields", () => {
    const url = githubIssueUrl(source, { kind: "bug", text: "Timer klingelt nicht\nauf dem iPad", version: "v1.8", device: "iPad" });
    expect(url?.startsWith(`${source}/issues/new?`)).toBe(true);
    expect(Object.fromEntries(params(url))).toEqual({
      template: "kh-fehler.yml",
      title: "[Fehler] Timer klingelt nicht",
      what: "Timer klingelt nicht\nauf dem iPad",
      version: "v1.8",
      device: "iPad",
    });
  });

  test("an idea opens the idea form, a long first line is cut", () => {
    const url = githubIssueUrl(source, { kind: "idea", text: "x".repeat(100), version: "v1.8", device: "" });
    expect(params(url).get("template")).toBe("kh-idee.yml");
    expect(params(url).get("idea")).toBe("x".repeat(100));
    expect(params(url).get("title")?.length).toBe("[Idee] ".length + 70);
  });

  test("no link when the source is not on GitHub", () => {
    expect(githubIssueUrl("https://gitlab.com/a/b", { kind: "bug", text: "x", version: "", device: "" })).toBeNull();
  });
});

describe("navigation", () => {
  test("everyone can report under Help", () => {
    expect(moreSections("home").help.map(target => target.key)).toContain("report");
  });

  test("only admins see the reports", () => {
    expect(settingsSections({ admin: true }, "home").family.map(target => target.key)).toContain("reports");
    expect(settingsSections({ admin: false }, "home").family.map(target => target.key)).not.toContain("reports");
  });
});
