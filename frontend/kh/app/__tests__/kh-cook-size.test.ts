// KH: tests for the type size of cook mode (v1.14): reading the stored choice, the scale of each size, and that a
// choice is kept on the device.
import { expect, test } from "vitest";
import { COOK_SIZE_SCALE, parseCookSize, useKhCookSize } from "../lib/cook-size";

test("a missing or unknown stored size is the standard", () => {
  expect(parseCookSize(null)).toBe("normal");
  expect(parseCookSize("huge")).toBe("normal");
  expect(parseCookSize("large")).toBe("large");
  expect(parseCookSize("xlarge")).toBe("xlarge");
});

test("each size is larger than the one before, the standard keeps today's size", () => {
  expect(COOK_SIZE_SCALE.normal).toBe(1);
  expect(COOK_SIZE_SCALE.large).toBeGreaterThan(COOK_SIZE_SCALE.normal);
  expect(COOK_SIZE_SCALE.xlarge).toBeGreaterThan(COOK_SIZE_SCALE.large);
});

test("a chosen size is kept on the device", () => {
  const size = useKhCookSize();
  size.value = "xlarge";
  expect(localStorage.getItem("kh-cook-size")).toBe("xlarge");
  size.value = "normal";
  expect(localStorage.getItem("kh-cook-size")).toBe("normal");
});
