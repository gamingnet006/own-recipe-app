// KH: the QR code as one SVG path (D115): it draws exactly the code's dark squares.
import { encode } from "uqr";
import { describe, expect, test } from "vitest";
import { qrCode } from "../lib/qr";

const ADDRESS = "https://kochheft.example/api/kh/print/r/0f9d6c1e-7a51-4c0e-9a55-2b8f3f0c7d11";

/** The squares a path of "M<x> <y>h<n>v1H<x>z" strips fills, as rows of a grid of SIZE. */
function painted(path: string, size: number): boolean[][] {
  const grid = Array.from({ length: size }, () => Array.from({ length: size }, () => false));
  for (const [, x, y, n] of path.matchAll(/M(\d+) (\d+)h(\d+)v1H\d+z/g)) {
    for (let i = 0; i < Number(n); i++) grid[Number(y)]![Number(x) + i] = true;
  }
  return grid;
}

describe("qrCode", () => {
  test("the path fills the code's dark squares and nothing else", () => {
    const { size, path } = qrCode(ADDRESS);
    const code = encode(ADDRESS, { ecc: "M", border: 2 });
    expect(size).toBe(code.size);
    expect(painted(path, size)).toEqual(code.data);
    expect(path.replace(/M\d+ \d+h\d+v1H\d+z/g, "")).toBe("");
  });
});
