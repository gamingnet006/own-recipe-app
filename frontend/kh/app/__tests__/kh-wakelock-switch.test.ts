// KH: Mealie's switch "Keep Screen Awake" on a device that refuses (an iPhone saving battery): the page says so instead of
// reporting an unhandled error.
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, expect, test, vi } from "vitest";
import { ref } from "vue";
import WakelockSwitch from "~/components/global/WakelockSwitch.vue";
import { i18n } from "~/tests/setup";
import de from "../../lang/de-DE.json";

const request = vi.hoisted(() => vi.fn());
vi.mock("@vueuse/core", async original => ({
  ...await original<object>(),
  useWakeLock: () => ({ isSupported: ref(true), isActive: ref(false), request, release: vi.fn() }),
}));
vi.mock("~/composables/use-users/preferences", () => ({ useUserExperiencePreferences: () => ref({ lockScreen: true }) }));
i18n.global.mergeLocaleMessage("en-US", de);

/** The text of the switch once the device has answered. */
async function render() {
  const wrapper = mount(WakelockSwitch, { global: { mocks: { $vuetify: { display: {} } }, stubs: { VSwitch: true } } });
  await flushPromises();
  return wrapper.text();
}

beforeEach(() => {
  request.mockReset();
});

test("a refusal shows the hint of the cooking steps", async () => {
  request.mockRejectedValue(new DOMException("denied", "NotAllowedError"));
  expect(await render()).toContain(de.kh.cook["lock-hint"]);
});

test("no hint while the screen stays on", async () => {
  request.mockResolvedValue(undefined);
  expect(await render()).toBe("");
});
