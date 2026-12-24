// KH: a download goes past the API client, so it has to name the app's language itself: a browser's own list of
// languages ("de-DE,de;q=0.9") is none the server knows, and Mealie's PDFs came out in English.
import { afterEach, expect, test, vi } from "vitest";
import { useDownloader } from "~/composables/api/use-downloader";

vi.mock("~/composables/use-global-i18n", () => ({ useGlobalI18n: () => ({ locale: { value: "de-DE" }, t: (key: string) => key }) }));

afterEach(() => vi.unstubAllGlobals());

test("a download asks for the language of the app", async () => {
  const request = vi.fn().mockResolvedValue(new Blob(["%PDF-"]));
  vi.stubGlobal("$fetch", request);
  window.URL.createObjectURL = vi.fn(() => "blob:test");
  window.URL.revokeObjectURL = vi.fn();
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});

  expect(await useDownloader()("/api/recipes/apfelkuchen/exports/pdf", "apfelkuchen.pdf")).toBe(true);
  expect(request).toHaveBeenCalledWith("/api/recipes/apfelkuchen/exports/pdf",
    expect.objectContaining({ headers: { "Accept-Language": "de-DE" } }));
});
