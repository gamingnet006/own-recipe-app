// KH: the book as one HTML document for the server's PDF (D100): the pages as the preview shows them, with the print
// CSS and the @page rule, so the PDF is the preview at the real size on every device, iPad and Safari too.
import printCss from "../assets/kh-print.css?raw";
import picturesCss from "../assets/kh-step-pictures.css?raw";
import thermomixCss from "../assets/kh-thermomix.css?raw";
import type { KhBookSettings } from "./api/books";
import { pageRule } from "./book-pages";

/** The whole document of the book whose pages ROOT shows (the preview's root element), in the language LANG; for a
 * PRINT_SHOP with bleed and crop marks. */
export function bookDocument(root: Element, settings: KhBookSettings, lang: string, printShop = false): string {
  const style = [printCss, thermomixCss, picturesCss, pageRule(settings, printShop)].join("\n");
  return `<!doctype html><html lang="${lang}"><head><meta charset="utf-8"><style>${style}</style></head><body>${root.outerHTML}</body></html>`;
}

/** The PDF's file name: TITLE without the signs that file systems refuse, else FALLBACK. */
export function pdfFileName(title: string | null, fallback: string): string {
  const name = (title ?? "").replace(/[\\/:*?"<>|]+/g, " ").replace(/\s+/g, " ").trim();
  return `${name || fallback}.pdf`;
}

/** Hands BLOB to the browser as a download named NAME. */
export function saveFile(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 60_000); // Safari still reads the file after click() returns
}
