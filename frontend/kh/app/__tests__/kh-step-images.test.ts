// KH: a tap on a photo in a step text opens it large, with the step's other photos to page through.
import { describe, expect, test } from "vitest";
import { stepPhotoTap } from "../lib/step-images";

/** A step text with two photos and a link, built node by node (no raw HTML in tests). */
function area() {
  const root = document.createElement("div");
  const p = root.appendChild(document.createElement("p"));
  for (const [src, alt] of [["/a.jpg", "A"], ["/b.jpg", ""]]) {
    const img = p.appendChild(document.createElement("img"));
    img.setAttribute("src", src!);
    img.alt = alt!;
  }
  root.appendChild(document.createElement("a"));
  return root;
}

describe("stepPhotoTap", () => {
  const root = area();

  test("lists the step's photos and starts at the tapped one", () => {
    expect(stepPhotoTap(root.querySelectorAll("img")[1]!, root)).toEqual({
      items: [{ src: "/a.jpg", alt: "A" }, { src: "/b.jpg", alt: undefined }],
      index: 1,
    });
  });

  test("a tap elsewhere in the text opens nothing", () => {
    expect(stepPhotoTap(root.querySelector("a"), root)).toBeNull();
    expect(stepPhotoTap(null, root)).toBeNull();
  });
});
