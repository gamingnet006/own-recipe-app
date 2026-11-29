// KH: tests for reporting problems (D97): the report as text to copy, the form filled in from a red hint, and the
// two destinations in the navigation.
import { describe, expect, test } from "vitest";
import { moreSections, settingsSections } from "../composables/use-kh-navigation";
import type { KhReport } from "../lib/api/reports";
import { reportAsText, reportLink, reportPrefill } from "../lib/reports";

const report: KhReport = {
  id: "r1", reporter: "Anna", text: "Der Timer klingelt nicht.", page: "/g/home/r/kuchen", version: "v1.8",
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

describe("navigation", () => {
  test("everyone can report under Help", () => {
    expect(moreSections("home", "u1").help.map(target => target.key)).toContain("report");
  });

  test("only admins see the reports", () => {
    expect(settingsSections({ admin: true }, "home").family.map(target => target.key)).toContain("reports");
    expect(settingsSections({ admin: false }, "home").family.map(target => target.key)).not.toContain("reports");
  });
});
