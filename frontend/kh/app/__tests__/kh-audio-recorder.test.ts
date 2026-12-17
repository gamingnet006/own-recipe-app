// KH: recording in the intake: the button runs the clock and stops, the limit stops by itself, the microphone is
// freed and a refused microphone is explained. Microphone and recorder are fakes.
import { flushPromises, mount } from "@vue/test-utils";
import { createI18n } from "vue-i18n";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import KhAudioRecorder from "../components/KhAudioRecorder.vue";
import { MAX_RECORDING_SECONDS } from "../lib/recording";
import de from "../../lang/de-DE.json";

const toast = vi.hoisted(() => ({ error: vi.fn() }));
vi.mock("~/composables/use-toast", () => ({ alert: toast }));

const track = { stop: vi.fn() };
const getUserMedia = vi.fn();

/** A recorder that hands over one piece when it stops, like the browser's. */
class FakeRecorder {
  mimeType = "audio/webm;codecs=opus";
  ondataavailable: ((event: { data: Blob }) => void) | null = null;
  onstop: (() => void) | null = null;
  start() {}
  stop() {
    this.ondataavailable?.({ data: new Blob(["sound"]) });
    this.onstop?.();
  }
}

function setup() {
  return mount(KhAudioRecorder, {
    props: { again: false },
    global: {
      plugins: [createVuetify({ components }), createI18n({ legacy: false, locale: "de", messages: { de } })],
      mocks: { $globals: { icons: { microphone: "mic", stop: "stop" } } },
    },
  });
}

async function press(wrapper: ReturnType<typeof setup>) {
  await wrapper.find("button").trigger("click");
  await flushPromises();
}

describe("KhAudioRecorder", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.stubGlobal("MediaRecorder", FakeRecorder);
    // on the real navigator: Vuetify reads its user agent
    Object.defineProperty(navigator, "mediaDevices", { value: { getUserMedia }, configurable: true });
    getUserMedia.mockReset().mockResolvedValue({ getTracks: () => [track] });
    track.stop.mockReset();
    toast.error.mockReset();
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  test("records until Stop and hands the recording on", async () => {
    const wrapper = setup();
    await press(wrapper);
    await vi.advanceTimersByTimeAsync(2000);
    expect(wrapper.text()).toContain("Stopp (0:02)");
    await press(wrapper);
    const [[file]] = wrapper.emitted("recorded") as [[File]];
    expect(file.name).toBe("recording.webm");
    expect(track.stop).toHaveBeenCalled(); // the microphone is free again
    expect(wrapper.text()).toContain("Aufnehmen");
  });

  test("stops by itself at the limit", async () => {
    const wrapper = setup();
    await press(wrapper);
    await vi.advanceTimersByTimeAsync(MAX_RECORDING_SECONDS * 1000);
    expect(wrapper.emitted("recorded")).toHaveLength(1);
  });

  test("says so when the microphone is refused", async () => {
    getUserMedia.mockRejectedValue(new DOMException("no", "NotAllowedError"));
    const wrapper = setup();
    await press(wrapper);
    expect(toast.error).toHaveBeenCalledWith(de.kh.drafts["record-denied"]);
    expect(wrapper.emitted("recorded")).toBeUndefined();
  });
});
