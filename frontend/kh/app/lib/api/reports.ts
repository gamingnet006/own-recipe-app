// KH: problem reports (D97) as a Mealie API class; the types are written by hand like the bell's
// (mealie/kh/reports/schemas.py).
import { BaseAPI } from "~/lib/api/base/base-clients";

const reports = "/api/kh/reports";
const adminReports = "/api/kh/admin/reports";

/** A problem ("bug") or a tip ("idea"). */
export type KhReportKind = "bug" | "idea";

/** One report as the admins' list shows it. */
export interface KhReport {
  id: string;
  kind: KhReportKind;
  reporter: string;
  text: string;
  page: string | null;
  version: string;
  device: string;
  hasPhoto: boolean;
  done: boolean;
  createdAt: string;
}

export class KhReportsApi extends BaseAPI {
  /** Reports a problem or an idea (form fields kind, text, page and an optional file). */
  async create(form: FormData) {
    return await this.requests.post<{ id: string }, FormData>(reports, form);
  }

  /** The group's newest reports, for admins. */
  async list() {
    return await this.requests.get<KhReport[]>(adminReports);
  }

  /** Ticks a report off, or opens it again. */
  async mark(id: string, done: boolean) {
    return await this.requests.patch<KhReport, { done: boolean }>(`${adminReports}/${id}`, { done });
  }

  /** Deletes a report with its photo. */
  async remove(id: string) {
    return await this.requests.delete(`${adminReports}/${id}`);
  }
}

/** Where a report's photo can be loaded (the session cookie signs the request in). */
export function reportPhotoUrl(id: string): string {
  return `${adminReports}/${id}/photo`;
}
