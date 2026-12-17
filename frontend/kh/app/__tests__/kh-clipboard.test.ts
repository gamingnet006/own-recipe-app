// KH: the intake's paste helpers: what the browser allows, a copied picture as a file, the link out of a share
// message, and a recording named after its type.
import { afterEach, describe, expect, test, vi } from "vitest";
import { canPaste, clipboardImage } from "../lib/clipboard";
import { canRecord, recordingFile } from "../lib/recording";
import { sharedAddress } from "../lib/shared-import";

/** A clipboard entry offering TYPES, each read as a blob of that type. */
function item(...types: string[]) {
  return { types, getType: async (type: string) => new Blob(["x"], { type }) };
}

afterEach(() => vi.unstubAllGlobals());

describe("clipboard", () => {
  test("paste buttons show only where the browser can read the clipboard", () => {
    vi.stubGlobal("navigator", {});
    expect([canPaste("text"), canPaste("image")]).toEqual([false, false]);
    vi.stubGlobal("navigator", { clipboard: { readText: vi.fn() } });
    expect([canPaste("text"), canPaste("image")]).toEqual([true, false]);
    vi.stubGlobal("navigator", { clipboard: { readText: vi.fn(), read: vi.fn() } });
    expect(canPaste("image")).toBe(true);
  });

  test("the first picture becomes a file, text alone gives none", async () => {
    const read = vi.fn().mockResolvedValue([item("text/plain"), item("text/html", "image/png")]);
    vi.stubGlobal("navigator", { clipboard: { read } });
    const file = await clipboardImage();
    expect([file?.name, file?.type]).toEqual(["clipboard.png", "image/png"]);
    read.mockResolvedValue([item("text/plain")]);
    expect(await clipboardImage()).toBeNull();
  });

  test("a refusal is not taken for an empty clipboard", async () => {
    vi.stubGlobal("navigator", { clipboard: { read: vi.fn().mockRejectedValue(new DOMException("no", "NotAllowedError")) } });
    await expect(clipboardImage()).rejects.toThrow();
  });

  test("the link comes out of a short share message, not out of a long text", () => {
    expect(sharedAddress("Schau mal: https://rezepte.example/kuchen.")).toBe("https://rezepte.example/kuchen");
    expect(sharedAddress(`${"Zutaten ".repeat(40)} https://rezepte.example/kuchen`)).toBe("");
  });
});

describe("recording", () => {
  test("the file is named after what the browser recorded", () => {
    expect(recordingFile([new Blob(["a"])], "audio/webm;codecs=opus")).toMatchObject({ name: "recording.webm", type: "audio/webm" });
    expect(recordingFile([new Blob(["a"])], "audio/mp4")).toMatchObject({ name: "recording.m4a", type: "audio/mp4" });
    expect(recordingFile([new Blob(["a"])], "")).toMatchObject({ name: "recording.webm", type: "audio/webm" });
  });

  test("no recording without a secure page", () => {
    vi.stubGlobal("isSecureContext", false);
    expect(canRecord()).toBe(false);
  });
});
