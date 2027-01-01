// KH: tests for saving a step's pictures (D120): a photo goes up small and under a name of its own, and from cook mode only
// this step changes, in the recipe as the server has it now; what fails says so and changes nothing.
import { flushPromises, mount, shallowMount } from "@vue/test-utils";
import { beforeEach, describe, expect, test, vi } from "vitest";
import { reactive, ref } from "vue";
import KhCookStep from "../components/KhCookStep.vue";
import KhStepPictures from "../components/KhStepPictures.vue";
import { useKhStepPictures } from "../composables/use-kh-step-pictures";
import { offlineCaching } from "../lib/offline";
import { joinPictures, photoTag, splitPictures, STEP_PHOTO } from "../lib/step-pictures";
import RecipePageInstructions from "~/components/Domain/Recipe/RecipePage/RecipePageParts/RecipePageInstructions.vue";
import { PageMode, usePageState } from "~/composables/recipe-page/shared-state";
import type { RecipeOut } from "~/lib/api/types/recipe";

const api = vi.hoisted(() => ({ createAsset: vi.fn(), getOne: vi.fn(), patchOne: vi.fn() }));
const toast = vi.hoisted(() => ({ error: vi.fn(), info: vi.fn() }));
vi.mock("~/composables/api", () => ({
  useUserApi: () => ({ recipes: api }),
  useStaticRoutes: () => ({ recipeAssetPath: (id: string, file: string) => `/api/media/recipes/${id}/assets/${file}` }),
}));
vi.mock("~/composables/use-toast", () => ({ alert: toast }));
vi.mock("vue-i18n", () => ({ useI18n: () => ({ t: (key: string) => key, locale: { value: "de-DE" } }) }));

vi.mock("~/composables/use-logged-in-state", () => ({ useLoggedInState: () => ({ isOwnGroup: ref(true) }) }));
vi.mock("~/composables/recipes/use-recipe-ingredients", () => ({ useIngredientTextParser: () => ({}) }));

const PHOTO = photoTag("/api/media/recipes/r1/assets/a.jpg");
const NEW = photoTag("/api/media/recipes/r1/assets/neu.jpg");
const file = new File(["x"], "image.jpg", { type: "image/jpeg" });
const asset = (fileName: string) => ({ name: fileName, icon: STEP_PHOTO, fileName });

/** A recipe with steps of these TEXTS and these files. */
const recipe = (texts: string[], files: string[] = []) => ({
  id: "r1", slug: "brot", assets: files.map(asset),
  recipeInstructions: texts.map((text, place) => ({ id: `s${place}`, text, ingredientReferences: [{ referenceId: `i${place}` }] })),
}) as unknown as RecipeOut;

const canvas = { width: 0, height: 0 };
let decode: () => Promise<void>;

beforeEach(() => {
  [api.createAsset, api.getOne, api.patchOne, toast.error, toast.info].forEach(mock => mock.mockReset());
  decode = () => Promise.resolve();
  vi.stubGlobal("Image", class {
    src = "";
    naturalWidth = 4000;
    naturalHeight = 3000;
    decode = () => decode();
  });
  URL.createObjectURL = () => "blob:photo";
  URL.revokeObjectURL = vi.fn();
  HTMLCanvasElement.prototype.getContext = (() => ({ fillRect: vi.fn(), drawImage: vi.fn() })) as never;
  HTMLCanvasElement.prototype.toBlob = function (done) {
    Object.assign(canvas, { width: this.width, height: this.height });
    done(new Blob(["small"], { type: "image/jpeg" }));
  };
  api.createAsset.mockResolvedValue({ data: asset("neu.jpg") });
  api.patchOne.mockImplementation((_slug, data) => Promise.resolve({ data: { ...recipe([]), ...data } }));
});

describe("uploading a photo", () => {
  test("it is made smaller first and gets a name of its own, since iOS calls every photo image.jpg", async () => {
    expect(await useKhStepPictures().upload("brot", file)).toEqual(asset("neu.jpg"));
    expect(canvas).toEqual({ width: 1600, height: 1200 });
    const [slug, sent] = api.createAsset.mock.calls[0]!;
    expect([slug, sent.extension, sent.file.type, sent.icon]).toEqual(["brot", "jpg", "image/jpeg", STEP_PHOTO]);
    expect(sent.name).toMatch(/^kh\.step-pictures\.own \d+\.\d+\.\d{4}, \d\d:\d\d:\d\d$/);
  });
  test("a file the browser cannot read is not sent, and the person hears why", async () => {
    decode = () => Promise.reject(new Error("no picture"));
    expect(await useKhStepPictures().upload("brot", file)).toBeNull();
    expect(api.createAsset).not.toHaveBeenCalled();
    expect(toast.error).toHaveBeenCalledWith("kh.step-pictures.unreadable");
  });
  test("a failed upload says so", async () => {
    api.createAsset.mockResolvedValue({ data: null, error: {} });
    expect(await useKhStepPictures().upload("brot", file)).toBeNull();
    expect(toast.error).toHaveBeenCalledWith("kh.step-pictures.failed");
  });
});

describe("the editor's Save", () => {
  test("comes after a photo still on its way, once the photo is at its step", async () => {
    let arrive = (_answer: object) => {};
    api.createAsset.mockReturnValue(new Promise(done => (arrive = done)));
    const order: string[] = [];
    useKhStepPictures().upload("brot", file).then(() => order.push("the step gets the photo"));
    const saving = useKhStepPictures().arrived().then(() => order.push("the recipe is saved"));
    await flushPromises();
    expect(order).toEqual([]);
    expect(toast.info).toHaveBeenCalledWith("kh.step-pictures.waiting");
    arrive({ data: asset("neu.jpg") });
    await saving;
    expect(order).toEqual(["the step gets the photo", "the recipe is saved"]);
  });
  test("waits for nothing when no photo is on its way, not even after one failed", async () => {
    api.createAsset.mockResolvedValue({ data: null, error: {} });
    await useKhStepPictures().upload("brot", file);
    await useKhStepPictures().arrived();
    expect(toast.info).not.toHaveBeenCalled();
  });
});

describe("saving from cook mode", () => {
  test("reads the recipe past the copies on the device: an old one would bring old steps back and lose the new photo", async () => {
    api.getOne.mockResolvedValue({ data: recipe(["Backen."]) });
    await useKhStepPictures().add(recipe(["Backen."]), 0, NEW);
    const address = `https://kueche.example/api/recipes/${api.getOne.mock.calls[0]![0]}`;
    expect(offlineCaching().filter(({ urlPattern }) => urlPattern instanceof RegExp && urlPattern.test(address))).toEqual([]);
  });
  test("a photo goes to this step of the recipe as it is now", async () => {
    const shown = recipe(["Rühren.", "Backen."]);
    api.getOne.mockResolvedValue({ data: recipe(["Lange rühren.", "Backen."], ["neu.jpg"]) }); // step 1 was edited meanwhile
    const saved = await useKhStepPictures().addPhoto(shown, 1, file);
    const sent = api.patchOne.mock.calls[0]![1];
    expect(sent.recipeInstructions.map((step: { text: string }) => step.text)).toEqual(["Lange rühren.", joinPictures("Backen.", [NEW])]);
    expect(sent.recipeInstructions[1].ingredientReferences).toEqual([{ referenceId: "i1" }]);
    expect(sent.assets).toEqual([asset("neu.jpg")]);
    expect(Object.keys(sent)).toEqual(["recipeInstructions", "assets"]);
    expect(saved?.recipeInstructions).toEqual(sent.recipeInstructions);
  });
  test("a drawing keeps the picture somebody else added a moment ago", async () => {
    api.getOne.mockResolvedValue({ data: recipe([joinPictures("Backen.", [PHOTO])], ["a.jpg"]) });
    await useKhStepPictures().add(recipe(["Backen."]), 0, NEW);
    expect(splitPictures(api.patchOne.mock.calls[0]![1].recipeInstructions[0].text).pictures).toEqual([PHOTO, NEW]);
  });
  test("a photo taken off takes its file along", async () => {
    const shown = recipe([joinPictures("Backen.", [PHOTO])], ["a.jpg", "rechnung.pdf"]);
    api.getOne.mockResolvedValue({ data: structuredClone(shown) });
    await useKhStepPictures().remove(shown, 0, PHOTO);
    const sent = api.patchOne.mock.calls[0]![1];
    expect([sent.recipeInstructions[0].text, sent.assets]).toEqual(["Backen.", [asset("rechnung.pdf")]]);
  });
  test("several changes in a row all count: each starts from what the one before it saved", async () => {
    let server = recipe([joinPictures("Backen.", [PHOTO, NEW])], ["a.jpg", "neu.jpg"]);
    const shown = structuredClone(server);
    api.getOne.mockImplementation(() => Promise.resolve({ data: structuredClone(server) }));
    api.patchOne.mockImplementation((_slug, data) => {
      server = { ...server, ...structuredClone(data) };
      return Promise.resolve({ data: server });
    });
    const pictures = useKhStepPictures();
    const first = pictures.remove(shown, 0, PHOTO);
    const last = useKhStepPictures().remove(shown, 0, NEW); // cook mode was left and opened again meanwhile
    const own = pictures.remove(shown, 0, NEW);
    await first;
    expect(pictures.busy.value).toBe(true); // its second change is still on its way
    await Promise.all([last, own]);
    expect(pictures.busy.value).toBe(false);
    expect([server.recipeInstructions![0]!.text, server.assets]).toEqual(["Backen.", []]);
  });
  test("a step that reads differently by now stays as it is", async () => {
    api.getOne.mockResolvedValue({ data: recipe(["Kneten."]) });
    expect(await useKhStepPictures().add(recipe(["Backen."]), 0, NEW)).toBeNull();
    expect(api.patchOne).not.toHaveBeenCalled();
    expect(toast.error).toHaveBeenCalledWith("kh.step-pictures.changed");
  });
  test.each([["loading", "getOne"], ["saving", "patchOne"]] as const)("without a network %s fails with a message", async (_name, call) => {
    api.getOne.mockResolvedValue({ data: recipe(["Backen."]) });
    api[call].mockReset().mockResolvedValue({ data: null, error: {} });
    const pictures = useKhStepPictures();
    expect(await pictures.add(recipe(["Backen."]), 0, NEW)).toBeNull();
    expect(toast.error).toHaveBeenCalledWith("kh.step-pictures.failed");
    expect(pictures.busy.value).toBe(false);
  });
});

describe("cook mode", () => {
  const cook = { step: ref(1), isFirst: ref(false), isLast: ref(false), next: vi.fn(), back: vi.fn(), goTo: vi.fn(), finish: vi.fn() };
  const onSaved = vi.fn();
  const open = (canEdit: boolean) => shallowMount(KhCookStep, {
    props: { recipe: recipe(["Rühren.", "Backen."]), scale: 1, cook: cook as never, canEdit, onSaved },
    global: { mocks: { $globals: { icons: {} } }, renderStubDefaultSlot: true },
  });

  beforeEach(() => {
    onSaved.mockReset();
    vi.stubGlobal("matchMedia", () => ({ matches: false, addEventListener: vi.fn(), removeEventListener: vi.fn() }));
  });
  test("whoever may edit the recipe adds a picture to the step on screen, and the page gets the saved recipe", async () => {
    api.getOne.mockResolvedValue({ data: recipe(["Rühren.", "Backen."]) });
    const page = open(true);
    page.findComponent(KhStepPictures).vm.$emit("add", NEW);
    await flushPromises();
    const [saved] = onSaved.mock.calls[0] as [RecipeOut];
    expect(saved.recipeInstructions!.map(step => step.text)).toEqual(["Rühren.", joinPictures("Backen.", [NEW])]);
  });
  test("the page gets it too when cook mode was left before the photo had arrived", async () => {
    api.getOne.mockResolvedValue({ data: recipe(["Rühren.", "Backen."]) });
    const page = open(true);
    page.findComponent(KhStepPictures).vm.$emit("photo", file);
    page.unmount();
    await flushPromises();
    expect(onSaved).toHaveBeenCalledOnce();
  });
  test("the page gets nothing when saving failed", async () => {
    api.getOne.mockResolvedValue({ data: null });
    const page = open(true);
    page.findComponent(KhStepPictures).vm.$emit("add", NEW);
    await flushPromises();
    expect(onSaved).not.toHaveBeenCalled();
  });
  test("everyone else has no button", () => {
    expect(open(false).findComponent(KhStepPictures).exists()).toBe(false);
  });
});

describe("the editor", () => {
  /** What the tests use of Mealie's step editor, mounted without its screen. */
  interface Editor {
    handleImageDrop: (index: number, files: File[]) => Promise<void>;
    insert: (place: number) => void;
    mergeAbove: (target: number, source: number) => void;
  }
  /** Chooses a photo for the step "Backen.", does CHANGE before it has arrived, and gives the texts and files after that. */
  async function photoWhile(change: (editor: Editor) => void) {
    let arrive = (_answer: object) => {};
    api.createAsset.mockReturnValue(new Promise(done => (arrive = done)));
    const shown = reactive(recipe(["Rühren.", "Backen."]));
    usePageState("brot").setMode(PageMode.EDIT);
    const page = mount({ ...RecipePageInstructions, render: () => null }, {
      props: { "recipe": shown, "modelValue": shown.recipeInstructions!, "assets": shown.assets!, "onUpdate:assets": assets => (shown.assets = assets) },
    });
    const editor = page.vm as unknown as Editor;
    const sending = editor.handleImageDrop(1, [file]);
    change(editor);
    await flushPromises();
    arrive({ data: asset("neu.jpg") });
    await sending;
    return { texts: shown.recipeInstructions!.map(step => step.text), files: shown.assets!.map(({ fileName }) => fileName) };
  }

  test("a photo goes to the step it was chosen for, wherever that stands by then", async () => {
    expect(await photoWhile(editor => editor.insert(0))).toEqual({
      texts: ["", "Rühren.", joinPictures("Backen.", [NEW])], files: ["neu.jpg"],
    });
  });
  test("a photo whose step is gone by then goes nowhere, and the person hears it", async () => {
    expect(await photoWhile(editor => editor.mergeAbove(0, 1))).toEqual({ texts: ["Rühren. Backen."], files: [] });
    expect(toast.error).toHaveBeenCalledWith("recipe.failed-to-attach-image");
  });
});
