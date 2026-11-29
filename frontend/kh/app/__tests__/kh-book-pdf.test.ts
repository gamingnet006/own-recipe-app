// KH: the document the server makes the PDF from (D100): the preview's pages with the print CSS and the page size,
// and a file name the file systems accept.
import { describe, expect, test } from "vitest";
import { defaultBookSettings } from "../lib/book";
import { bookDocument, pdfFileName } from "../lib/book-pdf";
import { pageRule } from "../lib/book-pages";

describe("book PDF", () => {
  test("the document holds the pages, the print CSS and the page size", () => {
    const root = document.createElement("div");
    root.className = "kh-print kh-preview";
    const sheet = root.appendChild(document.createElement("section"));
    sheet.className = "kh-sheet";
    sheet.textContent = "Apfelkuchen";
    const settings = { ...defaultBookSettings("Kuchen", null, 2026), format: "a5" as const, landscape: true };
    const html = bookDocument(root, settings, "de-DE");
    expect(html.startsWith("<!doctype html><html lang=\"de-DE\">")).toBe(true);
    expect(html).toContain("@page { size: 210mm 148mm; margin: 12mm; }");
    // the print CSS itself comes in as text (?raw), which vitest leaves empty; the browser check covers it
    expect(html).toContain("<section class=\"kh-sheet\">Apfelkuchen</section>");
    expect(pageRule(settings)).toBe("@page { size: 210mm 148mm; margin: 12mm; }");
  });

  test("the file name is the title without signs a file system refuses", () => {
    expect(pdfFileName("Omas Kuchen: Teil 1/2", "Kochbuch")).toBe("Omas Kuchen Teil 1 2.pdf");
    expect(pdfFileName("  ", "Kochbuch")).toBe("Kochbuch.pdf");
    expect(pdfFileName(null, "Cookbook")).toBe("Cookbook.pdf");
  });
});
