// KH: saving the pictures of a step (D120): an own photo goes up small, for the editor and for cook mode, and from cook
// mode a change is saved at once, in the recipe as the server has it now.
import { computed, ref } from "vue";
import { keptAssets, photoTag, splitPictures, STEP_PHOTO, withPicture, withoutPicture } from "../lib/step-pictures";
import { useStaticRoutes, useUserApi } from "~/composables/api";
import { alert } from "~/composables/use-toast";
import type { RecipeAsset, RecipeOut } from "~/lib/api/types/recipe";

/** The longest side of a step photo in pixels: sharp on a large screen and in the printed book, and quick to send. */
const MAX_SIDE = 1600;
const JPEG_QUALITY = 0.85;

/** The pictures on their way to a step, from the editor and from cook mode, even if that was left meanwhile. */
const underway = new Set<Promise<unknown>>();

/** Cook mode's last save. The next one waits for it: started from an older reading of the recipe, it would bring back what
 * that one took off. */
let lastSave: Promise<unknown> = Promise.resolve();

/** FILE drawn anew as a JPEG called NAME of at most MAX_SIDE: upright, and without the place where it was taken. Throws
 * when the browser cannot read it. */
async function smallPhoto(file: File, name: string): Promise<File> {
  const image = new Image();
  image.src = URL.createObjectURL(file);
  try {
    await image.decode();
    const scale = Math.min(1, MAX_SIDE / Math.max(image.naturalWidth, image.naturalHeight));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(image.naturalWidth * scale);
    canvas.height = Math.round(image.naturalHeight * scale);
    const context = canvas.getContext("2d")!;
    context.fillStyle = "#fff"; // under a picture with a clear ground, which a JPEG would show black
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob | null>(done => canvas.toBlob(done, "image/jpeg", JPEG_QUALITY));
    if (!blob) throw new Error("the canvas gave no picture");
    return new File([blob], name, { type: "image/jpeg" });
  }
  finally {
    URL.revokeObjectURL(image.src);
  }
}

/** Uploads photos and saves pictures of a step; BUSY while it does. Whatever fails shows a message and gives null. */
export function useKhStepPictures() {
  const api = useUserApi();
  const { recipeAssetPath } = useStaticRoutes();
  const { t, locale } = useI18n();
  const running = ref(0);
  const busy = computed(() => running.value > 0);

  /** Shows the message KEY and gives null, the answer of everything here that failed. */
  function fail(key: "unreadable" | "failed" | "changed"): null {
    alert.error(t(`kh.step-pictures.${key}`));
    return null;
  }

  /** Uploads FILE as a photo of the recipe SLUG. Its name carries the time: iOS calls every photo "image.jpg", and a
   * new photo at the address of a deleted one would show the old one from a cache. */
  async function send(slug: string, file: File): Promise<RecipeAsset | null> {
    const name = `${t("kh.step-pictures.own")} ${new Date().toLocaleString(locale.value)}`;
    const photo = await smallPhoto(file, `${name}.jpg`).catch(() => null);
    if (!photo) return fail("unreadable");
    const { data } = await api.recipes.createAsset(slug, { name, icon: STEP_PHOTO, file: photo, extension: "jpg" });
    return data ?? fail("failed");
  }

  /** Saves step PLACE of RECIPE with the text CHANGE makes of its text on the server, unless its words are others by
   * now. Returns the recipe as saved. */
  async function saveNow(recipe: RecipeOut, place: number, change: (text: string) => string): Promise<RecipeOut | null> {
    // The query leads past the copy on the device, which answers on a slow network (lib/offline.ts): old steps would come
    // back with it, and a new photo that is not among its files would be deleted.
    const { data: now } = await api.recipes.getOne(`${recipe.slug}?now`);
    if (!now) return fail("failed");
    const wordsOf = ({ recipeInstructions }: RecipeOut) => splitPictures(recipeInstructions?.[place]?.text ?? "").words;
    const step = now.recipeInstructions?.[place];
    if (!step || wordsOf(now) !== wordsOf(recipe)) return fail("changed");
    const before = step.text;
    step.text = change(before);
    const { data } = await api.recipes.patchOne(recipe.slug ?? "", { recipeInstructions: now.recipeInstructions, assets: keptAssets(now, before) });
    return data ?? fail("failed");
  }

  /** saveNow() after the save before it, whether that worked or not. */
  function save(...change: Parameters<typeof saveNow>): Promise<RecipeOut | null> {
    const next = () => saveNow(...change);
    const saved = lastSave.then(next, next);
    lastSave = saved;
    return saved;
  }

  /** Runs WORK with BUSY set, as one of the pictures that arrived() waits for. */
  function whileBusy<T>(work: () => Promise<T>): Promise<T> {
    running.value++;
    const picture: Promise<T> = work().finally(() => {
      running.value--;
      underway.delete(picture);
    });
    underway.add(picture);
    return picture;
  }

  /** Waits until every picture on its way is at its step, and says so. The editor opens and saves after that: a photo
   * that comes later would not be in the recipe it saves. */
  async function arrived(): Promise<void> {
    if (!underway.size) return;
    alert.info(t("kh.step-pictures.waiting"));
    await Promise.allSettled(underway);
  }

  const upload = (slug: string, file: File) => whileBusy(() => send(slug, file)); // for the editor, which keeps it until "Save"

  // Cook mode's three ways to change the pictures of step PLACE, each saved at once: a drawing, a picture off, a new photo
  const add = (recipe: RecipeOut, place: number, tag: string) => whileBusy(() => save(recipe, place, text => withPicture(text, tag)));
  const remove = (recipe: RecipeOut, place: number, tag: string) => whileBusy(() => save(recipe, place, text => withoutPicture(text, tag)));
  const addPhoto = (recipe: RecipeOut, place: number, file: File) => whileBusy(async () => {
    const asset = await send(recipe.slug ?? "", file);
    return asset && save(recipe, place, text => withPicture(text, photoTag(recipeAssetPath(recipe.id ?? "", asset.fileName ?? ""))));
  });

  return { busy, whileBusy, arrived, upload, add, addPhoto, remove };
}
