// KH: tests for the window of a step's pictures (D120): an own photo or a drawing goes to the step, the fitting drawings
// come first, nothing is offered twice, and a photo only goes after a second tap, because its file goes too.
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, test, vi } from "vitest";
import BaseDialog from "~/components/global/BaseDialog.vue";
import KhStepPictures from "../components/KhStepPictures.vue";
import { DRAWINGS, drawingTag } from "../lib/step-drawings";
import { joinPictures } from "../lib/step-pictures";
import { i18n } from "~/tests/setup";
import en from "../../lang/en-US.json";

i18n.global.mergeLocaleMessage("en-US", en);
const texts = en.kh["step-pictures"];
const PHOTO = "<img src=\"/api/media/recipes/r1/assets/a.jpg\" height=\"100%\" width=\"100%\"/>";
const FOLD = drawingTag("fold-in", texts.drawings["fold-in"].name, texts.drawings["fold-in"].tip);

beforeEach(() => {
  vi.stubGlobal("useNuxtApp", () => ({ $globals: { icons: {} } }));
});

/** The component at a step with WORDS and PICTURES, its window opened unless OPEN is false. */
async function show(words: string, pictures: string[] = [], { open = true, previews = false } = {}) {
  const page = mount(KhStepPictures, {
    props: { text: joinPictures(words, pictures), previews },
    global: {
      mocks: { $globals: { icons: {} } },
      stubs: {
        VBtn: { template: "<button type='button'><slot /></button>" },
        BaseDialog: { props: ["modelValue"], template: "<div v-if='modelValue' class='window'><slot /></div>" },
      },
    },
  });
  if (open) await page.find("button").trigger("click");
  return page;
}
type Page = Awaited<ReturnType<typeof show>>;
const names = (page: Page, part: string) => page.findAll(`.${part} .kh-tile`).map(tile => tile.text());
const press = (page: Page, label: string) => page.findAll("button").find(button => button.text() === label)!.trigger("click");

describe("the button", () => {
  test("says whether the step has pictures", async () => {
    expect((await show("Stir.", [], { open: false })).text()).toBe(texts.add);
    expect((await show("Stir.", [FOLD], { open: false })).text()).toBe(texts.change);
  });
  test("has small previews beside it in the editor, whose text field shows no pictures", async () => {
    const page = await show("Stir.", [FOLD, PHOTO], { open: false, previews: true });
    expect(page.findAll("img").map(img => [img.attributes("src"), img.attributes("alt")])).toEqual([
      ["/kh-steps/fold-in.svg", texts.drawings["fold-in"].name],
      ["/api/media/recipes/r1/assets/a.jpg", texts.own],
    ]);
  });
  test("is off without a connection, before somebody takes a photo that cannot be sent", async () => {
    expect((await show("Stir.", [], { open: false })).find("button").attributes("disabled")).toBeUndefined();
    vi.spyOn(navigator, "onLine", "get").mockReturnValue(false);
    expect((await show("Stir.", [], { open: false })).find("button").attributes("disabled")).toBeDefined();
    vi.restoreAllMocks();
  });
});

describe("the drawings", () => {
  test("those that fit the step come first, and none stands twice", async () => {
    const page = await show("Separate the eggs and fold in the flour.");
    expect(names(page, "kh-fitting")).toEqual([texts.drawings["fold-in"].name, texts.drawings["separate-eggs"].name]);
    expect(names(page, "kh-all")).toHaveLength(DRAWINGS.length - 2);
  });
  test("one the step has already is not offered again", async () => {
    const page = await show("Fold in the flour.", [FOLD]);
    expect(page.find(".kh-fitting").exists()).toBe(false);
    expect(names(page, "kh-all")).not.toContain(texts.drawings["fold-in"].name);
  });
  test("a tap adds it with its name and tip and closes the window", async () => {
    const page = await show("Fold in the flour.");
    await page.find(".kh-fitting .kh-tile").trigger("click");
    expect(page.emitted("add")).toEqual([[FOLD]]);
    expect(page.find(".window").exists()).toBe(false);
  });
});

test("an own photo goes to the parent, which uploads it", async () => {
  const page = await show("Stir.");
  const file = new File(["x"], "image.jpg", { type: "image/jpeg" });
  const input = page.find<HTMLInputElement>("input[type=file]");
  expect(input.attributes("capture")).toBeUndefined(); // iOS then offers the camera and the library
  Object.defineProperty(input.element, "files", { value: [file] });
  await input.trigger("change");
  expect(page.emitted("photo")).toEqual([[file]]);
  expect(page.find(".window").exists()).toBe(false);
});

describe("taking a picture off", () => {
  test("a drawing goes at once", async () => {
    const page = await show("Stir.", [FOLD]);
    await press(page, texts.remove);
    expect(page.emitted("remove")).toEqual([[FOLD]]);
  });
  test("a photo only after a second tap", async () => {
    const page = await show("Stir.", [PHOTO]);
    await press(page, texts.remove);
    expect(page.emitted("remove")).toBeUndefined();
    expect(page.text()).toContain(texts["remove-photo"]);
    await press(page, texts.remove);
    expect(page.emitted("remove")).toEqual([[PHOTO]]);
  });
  test("and not when the person changes their mind", async () => {
    const page = await show("Stir.", [PHOTO]);
    await press(page, texts.remove);
    await press(page, i18n.global.t("general.cancel"));
    expect(page.text()).not.toContain(texts["remove-photo"]);
    expect(page.emitted("remove")).toBeUndefined();
  });
});

test("the Enter key presses a button of the window and does not close it", async () => {
  const page = mount(KhStepPictures, {
    props: { text: joinPictures("Stir.", [PHOTO]) },
    global: {
      components: { BaseDialog },
      mocks: { $globals: { icons: {} }, $vuetify: { display: { xs: false } } },
      stubs: {
        VBtn: { template: "<button type='button'><slot /></button>" },
        VDialog: { props: ["modelValue"], template: "<div v-if='modelValue' class='window'><slot /></div>" },
      },
    },
  });
  await page.find("button").trigger("click");
  await page.find(".window button").trigger("keydown", { key: "Enter" });
  expect(page.find(".window").exists()).toBe(true);
});
