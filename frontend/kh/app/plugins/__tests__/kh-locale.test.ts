// KH: the page names the language it is shown in, so that screen readers pick the right voice.
import { afterEach, expect, test, vi } from "vitest";

vi.mock("../../composables/use-kh-locale", () => ({ applyKhLocale: vi.fn() }));
vi.stubGlobal("defineNuxtPlugin", (plugin: unknown) => plugin);

afterEach(() => document.documentElement.removeAttribute("lang"));

test("<html lang> follows the language on the screen", async () => {
  const { default: plugin } = await import("../kh-locale.client");
  const locale = ref("de-DE");
  await (plugin as unknown as { setup: (app: object) => Promise<void> }).setup({ $i18n: { locale } });
  expect(document.documentElement.lang).toBe("de-DE");
  locale.value = "en-US";
  await nextTick();
  expect(document.documentElement.lang).toBe("en-US");
});
