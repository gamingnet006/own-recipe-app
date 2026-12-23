// KH: a text as a QR code for an inline SVG (D115), drawn here, so no address goes to a QR service. One path instead of
// uqr's own SVG text: it needs no v-html, and a book with hundreds of codes stays small enough for the server's PDF.
import { encode } from "uqr";

/** TEXT as a code: its width in squares, quiet edge included, and the path of its dark squares, a strip per run. */
export function qrCode(text: string): { size: number; path: string } {
  const { size, data } = encode(text, { ecc: "M", border: 2 }); // "M": a stain on the page does not kill the code
  const path = data.flatMap((row, y) =>
    row.flatMap((dark, x) => (dark && !row[x - 1] ? [`M${x} ${y}h${row.indexOf(false, x) - x}v1H${x}z`] : [])),
  ).join("");
  return { size, path };
}
