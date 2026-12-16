// KH: setting up a local AI (D107): the check lists the models at the address or says what is wrong, and adding hands
// the chosen model on to the settings with the placeholder key a local AI ignores.
import { flushPromises, mount } from "@vue/test-utils";
import { createI18n } from "vue-i18n";
import { beforeEach, describe, expect, test, vi } from "vitest";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import KhAiLocalSetup from "../components/KhAiLocalSetup.vue";
import de from "../../lang/de-DE.json";
import en from "../../lang/en-US.json";

const localModels = vi.hoisted(() => vi.fn());
vi.mock("../composables/use-kh-ai", () => ({ useKhAiApi: () => ({ localModels }) }));

function setup() {
  return mount(KhAiLocalSetup, {
    global: {
      plugins: [createVuetify({ components }), createI18n({ legacy: false, locale: "de", messages: { de, en } })],
      mocks: { $khFeatures: { sourceUrl: "https://example.org/kochheft" } },
    },
  });
}

async function press(wrapper: ReturnType<typeof setup>, label: string) {
  await wrapper.findAll("button").find(button => button.text().includes(label))!.trigger("click");
  await flushPromises();
}

describe("KhAiLocalSetup", () => {
  beforeEach(() => localModels.mockReset());

  test("lists the models and adds the chosen one", async () => {
    localModels.mockResolvedValue({ data: { models: ["llama3.2:latest", "qwen3:8b"] } });
    const wrapper = setup();
    await press(wrapper, "Verbindung prüfen");
    expect(localModels).toHaveBeenCalledWith("http://host.docker.internal:11434/v1");
    await press(wrapper, "Hinzufügen");
    expect(wrapper.emitted("add")).toEqual([[{
      name: "Lokale KI",
      model: "llama3.2:latest",
      baseUrl: "http://host.docker.internal:11434/v1",
      apiKey: "local",
    }]]);
  });

  test("says when nothing answers or no model is there", async () => {
    localModels.mockResolvedValue({ data: null });
    const wrapper = setup();
    await press(wrapper, "Verbindung prüfen");
    expect(wrapper.text()).toContain("antwortet keine KI");
    expect(wrapper.text()).not.toContain("Hinzufügen");
    localModels.mockResolvedValue({ data: { models: [] } });
    await press(wrapper, "Verbindung prüfen");
    expect(wrapper.text()).toContain("noch kein Modell");
  });
});
