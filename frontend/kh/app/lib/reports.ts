// KH: problem reports and ideas (D97): a report as text to copy (into a chat with whoever fixes it), the form filled
// in from the "Report" button of a red hint, and the public GitHub issue a report can be passed on as.
import type { LocationQuery } from "vue-router";
import type { KhReport, KhReportKind } from "./api/reports";

type Translate = (key: string, values?: Record<string, string>) => string;

const MAX_HINT = 500; // a hint's message longer than this is cut in the form

/** The report as plain text: who and when, page, version and device, then what happened. */
export function reportAsText(report: KhReport, t: Translate, when: (date: Date) => string): string {
  const lines = [
    t("kh.report.by", { name: report.reporter, when: when(new Date(report.createdAt)) }),
    ...(report.page ? [t("kh.report.page", { page: report.page })] : []),
    t("kh.report.details", { version: report.version, device: report.device }),
    "",
    report.text,
  ];
  return lines.join("\n");
}

/** What the form starts with: a red hint's message (msg) and the in-app page it came from (from). Anything else,
 * such as a full web address, is left out. */
export function reportPrefill(query: LocationQuery | Record<string, unknown>, t: Translate): { text: string; page: string } {
  const one = (value: unknown) => (typeof value === "string" ? value : "");
  const message = one(query.msg).trim().slice(0, MAX_HINT);
  const from = one(query.from);
  return {
    text: message ? `${t("kh.report.from-hint", { message })}\n\n` : "",
    page: from.startsWith("/") && !from.startsWith("//") ? from : "",
  };
}

/** Where a red hint's "Report" button leads: the form with the hint's message and the page it showed on; null without
 * a group (signed out) and on the form itself. */
export function reportLink(groupSlug: string | undefined, message: string, from: string): string | null {
  if (!groupSlug || from.endsWith("/fehler-melden")) return null;
  const query = new URLSearchParams({ msg: message, from });
  return `/g/${groupSlug}/fehler-melden?${query.toString()}`;
}

const TITLE_LENGTH = 70; // characters of the text that become the issue's title
// the issue forms in .github/ISSUE_TEMPLATE and the ids of their fields
const ISSUE_FORMS: Record<KhReportKind, { template: string; prefix: string; field: string }> = {
  bug: { template: "kh-fehler.yml", prefix: "[Fehler] ", field: "what" },
  idea: { template: "kh-idee.yml", prefix: "[Idee] ", field: "idea" },
};

/** The page that opens a new GitHub issue at SOURCE_URL, filled in with exactly these fields; null when the source
 * is not on GitHub. The person sends it there with their own account, nothing goes out before. */
export function githubIssueUrl(
  sourceUrl: string,
  issue: { kind: KhReportKind; text: string; version: string; device: string },
): string | null {
  const repo = /^https:\/\/github\.com\/[\w.-]+\/[\w.-]+/.exec(sourceUrl.trim())?.[0];
  if (!repo) return null;
  const form = ISSUE_FORMS[issue.kind];
  const firstLine = issue.text.trim().split("\n")[0] ?? "";
  const title = firstLine.length > TITLE_LENGTH ? `${firstLine.slice(0, TITLE_LENGTH - 1).trimEnd()}…` : firstLine;
  const query = new URLSearchParams({
    template: form.template,
    title: form.prefix + title,
    [form.field]: issue.text.trim(),
    version: issue.version,
    device: issue.device,
  });
  return `${repo}/issues/new?${query.toString()}`;
}
