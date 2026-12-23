// KH: tests for the notifications page (D75): what blocks a device, the key conversion, that every event has its text
// in both languages, and that quick switches do not undo each other.
import { config, flushPromises, mount } from "@vue/test-utils";
import { createI18n } from "vue-i18n";
import { describe, expect, test, vi } from "vitest";
import NotificationsPage from "../pages/mitteilungen.vue";
import { EVENTS, keyToBytes, pushBlocker, type KhPushEnv } from "../lib/notifications";
import khTexts from "../../lang/en-US.json";
import khTextsDe from "../../lang/de-DE.json";

const requests = vi.hoisted(() => ({ get: vi.fn(), put: vi.fn() }));
vi.mock("~/composables/api/api-client", () => ({ useRequests: () => requests }));
config.global.plugins = []; // the page's $t would reach the global test i18n first, which holds Mealie's texts only

const IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile/15E148 Safari/604.1";
const MAC = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Version/18.0 Safari/605.1.15";
const env = (over: Partial<KhPushEnv>): KhPushEnv => ({
  userAgent: MAC, touchPoints: 0, installed: false, apis: true, permission: "default", ...over,
});

describe("pushBlocker", () => {
  test("a computer browser with the APIs is free to go", () => {
    expect(pushBlocker(env({}))).toBeNull();
  });

  test("iPhone and iPad need the app on the home screen first, even when an API is missing", () => {
    expect(pushBlocker(env({ userAgent: IPHONE, touchPoints: 5, apis: false }))).toBe("install-first");
    expect(pushBlocker(env({ touchPoints: 5 }))).toBe("install-first"); // iPadOS names itself Macintosh
    expect(pushBlocker(env({ userAgent: IPHONE, touchPoints: 5, installed: true }))).toBeNull();
  });

  test("missing APIs and a refused permission are told apart", () => {
    expect(pushBlocker(env({ apis: false }))).toBe("unsupported");
    expect(pushBlocker(env({ permission: "denied" }))).toBe("denied");
  });
});

test("keyToBytes decodes URL-safe base64 with and without padding", () => {
  expect(Array.from(keyToBytes("AQID"))).toEqual([1, 2, 3]);
  expect(Array.from(keyToBytes("-_8"))).toEqual([251, 255]);
});

test("every event has a title and a text in both languages", () => {
  for (const texts of [khTexts, khTextsDe]) {
    const events = texts.kh.notifications.events as Record<string, { title: string; text: string }>;
    for (const event of EVENTS) {
      expect(events[event]?.title, event).toBeTruthy();
      expect(events[event]?.text, event).toBeTruthy();
    }
  }
});

test("two quick switches on the page are both saved", async () => {
  vi.stubGlobal("definePageMeta", () => {});
  vi.stubGlobal("useSeoMeta", () => {});
  vi.stubGlobal("matchMedia", () => ({ matches: false }));
  const stored = { ...Object.fromEntries(EVENTS.map(event => [event, true])), eveningTime: "18:00" };
  requests.get.mockImplementation((url: string) => Promise.resolve({ data: url.endsWith("/settings") ? stored : [] }));
  const waiting: (() => void)[] = [];
  requests.put.mockImplementation((_url: string, body: object) => new Promise(resolve => waiting.push(() => resolve({ data: body }))));
  const slotted = { template: "<div><slot /></div>" };
  const wrapper = mount(NotificationsPage, {
    global: {
      plugins: [createI18n({ legacy: false, locale: "de", messages: { de: khTextsDe }, missingWarn: false, fallbackWarn: false })],
      stubs: {
        BasePageTitle: true, VContainer: slotted, VCard: slotted, VCardText: slotted, VCardActions: true, VAlert: true, VTextField: true,
        VSwitch: { name: "VSwitch", props: ["modelValue"], template: "<i />" },
      },
    },
  });
  await flushPromises();
  const switches = () => wrapper.findAllComponents({ name: "VSwitch" }).slice(1); // the first one is this device's
  switches()[0]!.vm.$emit("update:modelValue", false);
  switches()[1]!.vm.$emit("update:modelValue", false);
  while (waiting.length) {
    waiting.shift()!();
    await flushPromises();
  }
  const expected = { ...stored, [EVENTS[0]!]: false, [EVENTS[1]!]: false };
  expect(requests.put.mock.lastCall![1]).toEqual(expected);
  expect(switches().slice(0, 3).map(one => one.props("modelValue"))).toEqual([false, false, true]);
});
