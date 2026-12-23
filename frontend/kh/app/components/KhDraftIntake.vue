<!-- KH: the form of the intake (phase 2, on the drafts page since D38): a link, a text or photos become a draft,
which is recognized in the background and then waits in the list above for a review. The page gives it its heading. -->
<template>
  <section>
    <v-alert
      v-if="!online"
      type="warning"
      variant="tonal"
      density="compact"
      class="mb-3"
      role="status"
    >
      {{ $t("kh.connection.needs") }}
    </v-alert>
    <!-- D39: when no AI provider is set up or free, photos and texts would fail; links with recipe data still work -->
    <v-alert
      v-if="aiHint"
      type="info"
      variant="tonal"
      density="compact"
      :icon="false"
      class="mb-3 text-body-2"
    >
      {{ $t(aiHint) }}
    </v-alert>
    <v-alert
      v-if="summary"
      type="info"
      variant="tonal"
      density="compact"
      closable
      class="mb-3"
      @click:close="summary = ''"
    >
      {{ summary }}
    </v-alert>
    <v-row dense>
      <v-col v-for="option in sources" :key="option.source" :cols="columns">
        <v-btn
          block
          :disabled="!online"
          height="72"
          :color="source === option.source ? 'primary' : 'kh-hint'"
          stacked
          variant="flat"
          :prepend-icon="option.icon"
          @click="choose(option.source)"
        >
          {{ $t(`kh.drafts.source.${option.source}`) }}
        </v-btn>
      </v-col>
    </v-row>

    <v-form v-if="source" class="mt-4" @submit.prevent="submit">
      <v-text-field
        v-if="source === 'link'"
        v-model="link"
        type="url"
        autofocus
        :label="$t('kh.drafts.link-label')"
        :rules="[validators.url]"
      />
      <!-- a line of its own, so it does not sit next to the submit button -->
      <div v-if="source === 'link' && pastable.text" class="mb-4">
        <v-btn variant="tonal" :prepend-icon="$globals.icons.contentPaste" @click="pasteLink">
          {{ $t("kh.drafts.paste") }}
        </v-btn>
      </div>
      <!-- D5: a video link is not fetched; its description or a screenshot makes the draft, the link stays the source -->
      <v-alert v-if="videoLink" type="info" variant="tonal" density="compact" class="mb-3">
        {{ $t("kh.drafts.error.video_link") }}
      </v-alert>
      <v-textarea
        v-if="source === 'text' || videoLink"
        v-model="text"
        auto-grow
        autofocus
        rows="6"
        :label="$t('kh.drafts.text-label')"
      />
      <!-- a line of its own, so it does not sit next to the submit button -->
      <div v-if="(source === 'text' || videoLink) && pastable.text" class="mb-4">
        <v-btn variant="tonal" :prepend-icon="$globals.icons.contentPaste" @click="pasteIntoText">
          {{ $t("kh.drafts.paste") }}
        </v-btn>
      </div>
      <div v-if="source === 'image' || videoLink">
        <div v-if="photos.length" class="d-flex flex-wrap ga-2 mb-3">
          <div v-for="(photo, index) in photos" :key="photo.url" class="kh-photo">
            <v-img :src="photo.url" width="88" height="88" cover rounded />
            <KhPhotoMove
              v-if="photos.length > 1"
              :index="index"
              :count="photos.length"
              class="kh-photo-move"
              @order="order => (photos = applyOrder(photos, order))"
            />
            <v-btn
              icon
              size="x-small"
              class="kh-photo-remove"
              :aria-label="$t('kh.drafts.remove-photo')"
              @click="removePhoto(index)"
            >
              <v-icon :icon="$globals.icons.close" />
            </v-btn>
          </div>
        </div>
        <p v-if="photos.length > 1" class="text-caption mb-2">
          {{ $t("kh.drafts.photo-first-hint") }}
        </p>
        <div class="d-flex flex-wrap ga-2">
          <v-btn variant="tonal" :prepend-icon="$globals.icons.createAlt" @click="picker?.click()">
            {{ $t("kh.drafts.add-photos") }}
          </v-btn>
          <v-btn v-if="pastable.image" variant="tonal" :prepend-icon="$globals.icons.contentPaste" @click="pastePhoto">
            {{ $t("kh.drafts.paste-photo") }}
          </v-btn>
        </div>
      </div>
      <!-- P7.3: an own recording, only while a Whisper server is set; recorded right here or chosen as a file -->
      <div v-if="source === 'media'">
        <div v-if="recording" class="mb-3">
          <div>{{ recording.name }}</div>
          <audio :src="recordingUrl" controls class="mt-2" />
        </div>
        <div class="d-flex flex-wrap ga-2">
          <KhAudioRecorder v-if="pastable.recording" :again="recording !== null" :save="(sound: File) => (recording = sound)" />
          <v-btn variant="tonal" :prepend-icon="$globals.icons.createAlt" @click="mediaPicker?.click()">
            {{ $t("kh.drafts.choose-media") }}
          </v-btn>
        </div>
      </div>
      <!-- D62: a text file or a ZIP of texts and photos -->
      <div v-if="source === 'file'">
        <div v-if="file" class="mb-3">
          {{ file.name }}
        </div>
        <v-btn variant="tonal" :prepend-icon="$globals.icons.createAlt" @click="filePicker?.click()">
          {{ $t("kh.drafts.choose-file") }}
        </v-btn>
        <v-progress-linear v-if="sending && source === 'file'" :model-value="uploaded * 100" class="mt-3" />
      </div>
      <v-btn type="submit" color="success" class="mt-4" :loading="sending" :disabled="!complete || !online">
        {{ $t("general.submit") }}
      </v-btn>
    </v-form>
    <input
      ref="filePicker"
      type="file"
      accept=".txt,.md,.zip,.pdf,text/plain,application/zip,application/pdf"
      hidden
      @change="chooseFile"
    >
    <input
      ref="mediaPicker"
      type="file"
      accept="audio/*,video/*"
      hidden
      @change="chooseRecording"
    >
    <!-- No capture attribute: iOS then offers the camera and the photo library -->
    <input
      ref="picker"
      type="file"
      accept="image/*"
      multiple
      hidden
      @change="addPhotos"
    >
  </section>
</template>

<script setup lang="ts">
import type { KhDraftSource } from "~~/kh/app/lib/api/drafts";
import { asksForTextInstead, errorText, fileSummary, requestError, useKhDraftsApi } from "~~/kh/app/composables/use-kh-drafts";
import { applyOrder } from "~~/kh/app/lib/photo-order";
import { canPaste, clipboardImage } from "~~/kh/app/lib/clipboard";
import { canRecord } from "~~/kh/app/lib/recording";
import { sharedAddress } from "~~/kh/app/lib/shared-import";
import { aiHintKey, useKhAiApi } from "~~/kh/app/composables/use-kh-ai";
import { khAddons } from "~~/kh/app/composables/use-kh-addons";
import { useKhOnline } from "~~/kh/app/composables/use-kh-connection";
import { alert } from "~/composables/use-toast";
import { validators } from "~/composables/use-validators";

// A link or text shared to the app arrives through Mealie's import page, which leads to the intake with it (D57)
const props = defineProps<{ sharedLink: string; sharedText: string }>();
const emit = defineEmits<{ submitted: [] }>();

const i18n = useI18n();
const online = useKhOnline(); // an intake needs the server (and its AI)
const { $globals, $khFeatures } = useNuxtApp();
const api = useKhDraftsApi();

// The hint when no AI provider is set up or free right now (D39), asked once when the intake opens
const aiHint = ref<string | null>(null);
// What this browser allows here (paste, the microphone); asked once the page runs in it
const pastable = reactive({ text: false, image: false, recording: false });
onMounted(async () => {
  Object.assign(pastable, { text: canPaste("text"), image: canPaste("image"), recording: canRecord() });
  const { data } = await useKhAiApi().status();
  aiHint.value = aiHintKey(data);
});

// "media" and "file" are only options of the form: the drafts they make are text or photo drafts (P7.3, D62)
type IntakeSource = KhDraftSource | "media" | "file";
const sources: { source: IntakeSource; icon: string }[] = [
  { source: "link", icon: $globals.icons.link },
  { source: "text", icon: $globals.icons.textBox },
  { source: "image", icon: $globals.icons.fileImage },
  { source: "file", icon: $globals.icons.file },
  ...($khFeatures.media && khAddons.enabled.whisper ? [{ source: "media" as const, icon: $globals.icons.microphone }] : []),
];

const columns = sources.length > 4 ? 4 : 12 / sources.length; // five buttons would not divide the 12 columns
const source = ref<IntakeSource | null>(props.sharedLink ? "link" : props.sharedText ? "text" : null);
const link = ref(props.sharedLink);
const text = ref(props.sharedText);
// The chosen photos with a preview address each, given back to the browser when a photo goes or the page is left
const photos = ref<{ file: File; url: string }[]>([]);
const picker = ref<HTMLInputElement | null>(null);
const mediaPicker = ref<HTMLInputElement | null>(null);
const recording = ref<File | null>(null);
const filePicker = ref<HTMLInputElement | null>(null);
const file = ref<File | null>(null);
const uploaded = ref(0); // share of the file sent so far, 0 to 1
const summary = ref(""); // what the last file import made and left out
const sending = ref(false);

// A video link asks for text or photos too (D5), unless the own video helper reads it (D103)
const videoLink = computed(() => source.value === "link" && asksForTextInstead(link.value, $khFeatures.videoHelper, $khFeatures.youtube));

const complete = computed(() => {
  if (videoLink.value) return text.value.trim() !== "" || photos.value.length > 0;
  if (source.value === "link") return validators.url(link.value) === true;
  if (source.value === "text") return text.value.trim() !== "";
  if (source.value === "media") return recording.value !== null;
  if (source.value === "file") return file.value !== null;
  return photos.value.length > 0;
});

/** Picks what to hand in; photos open the camera or photo library right away. */
function choose(kind: IntakeSource) {
  source.value = kind;
  if (kind === "image" && !photos.value.length) picker.value?.click();
  if (kind === "media" && !recording.value && !pastable.recording) mediaPicker.value?.click(); // else: record or file
  if (kind === "file" && !file.value) filePicker.value?.click();
}

/** Takes the one chosen file. */
function chooseFile(event: Event) {
  const input = event.target as HTMLInputElement;
  file.value = input.files?.[0] ?? null;
  input.value = "";
}

/** Takes the one chosen recording. */
function chooseRecording(event: Event) {
  const input = event.target as HTMLInputElement;
  recording.value = input.files?.[0] ?? null;
  input.value = "";
}

// The chosen or recorded sound to listen to before sending, given back to the browser when it changes
const recordingUrl = ref("");
watch(recording, (now) => {
  if (recordingUrl.value) URL.revokeObjectURL(recordingUrl.value);
  recordingUrl.value = now ? URL.createObjectURL(now) : "";
});

/** Runs a paste and says why nothing came: no access (refused, or the iPhone's "Paste" bubble dismissed) or nothing
 * fitting on the clipboard (MISSING). */
async function fromClipboard<T>(read: () => Promise<T | null>, missing: string): Promise<T | null> {
  try {
    const found = await read();
    if (found) return found;
    alert.info(i18n.t(missing));
  }
  catch {
    alert.error(i18n.t("kh.drafts.paste-denied"));
  }
  return null;
}

/** Puts the clipboard's link into the field, also out of a short share message; sending stays a tap of its own. */
async function pasteLink() {
  const read = async () => sharedAddress(await navigator.clipboard.readText()) || null;
  const address = await fromClipboard(read, "kh.drafts.paste-no-link");
  if (address) link.value = address;
}

/** Adds the clipboard's text below what the field already holds. */
async function pasteIntoText() {
  const read = async () => (await navigator.clipboard.readText()).trim() || null;
  const pasted = await fromClipboard(read, "kh.drafts.paste-no-text");
  if (pasted) text.value = text.value.trim() ? `${text.value.trimEnd()}\n\n${pasted}` : pasted;
}

/** Adds a copied picture, e.g. a screenshot, to the photos. */
async function pastePhoto() {
  const image = await fromClipboard(clipboardImage, "kh.drafts.paste-no-image");
  if (image) photos.value = [...photos.value, { file: image, url: URL.createObjectURL(image) }];
}

/** Collects the chosen photos, so a recipe on several pages can be photographed one page at a time. */
function addPhotos(event: Event) {
  const input = event.target as HTMLInputElement;
  const added = Array.from(input.files ?? []).map(file => ({ file, url: URL.createObjectURL(file) }));
  photos.value = [...photos.value, ...added];
  input.value = ""; // so the same photo can be chosen again
}

/** Takes a photo out again, e.g. a blurry one or one too many. */
function removePhoto(index: number) {
  URL.revokeObjectURL(photos.value[index]!.url);
  photos.value = photos.value.filter((_, i) => i !== index);
}

/** Empties the form for the next recipe and gives the previews back to the browser. */
function clear() {
  photos.value.forEach(photo => URL.revokeObjectURL(photo.url));
  photos.value = [];
  link.value = "";
  text.value = "";
  recording.value = null;
  file.value = null;
  source.value = null;
}

onBeforeUnmount(() => {
  photos.value.forEach(photo => URL.revokeObjectURL(photo.url));
  if (recordingUrl.value) URL.revokeObjectURL(recordingUrl.value);
});

/** Hands in the chosen source only; the list below then shows the new draft while it is recognized. */
async function submit() {
  if (sending.value) return; // Enter in the link field while sending would make a second draft
  if (source.value === "file") return await submitFile();
  const form = new FormData();
  if (source.value === "link") form.append("url", link.value.trim());
  if (source.value === "text" || (videoLink.value && text.value.trim())) form.append("text", text.value.trim());
  if (source.value === "media" && recording.value) form.append("media", recording.value);
  if (source.value === "image" || videoLink.value) photos.value.forEach(photo => form.append("images", photo.file));

  sending.value = true;
  const { error } = await api.create(form);
  sending.value = false;
  if (error) {
    alert.error(errorText(requestError(error).code, i18n.t));
    return;
  }
  clear();
  emit("submitted");
}

/** Hands in the chosen file; the answer says how many drafts it made and what it left out (D62). */
async function submitFile() {
  if (!file.value) return;
  sending.value = true;
  uploaded.value = 0;
  const { data, error } = await api.createFromFile(file.value, share => (uploaded.value = share));
  sending.value = false;
  if (error || !data) {
    alert.error(errorText(requestError(error).code, i18n.t));
    return;
  }
  summary.value = fileSummary(data, i18n.t);
  clear();
  emit("submitted");
}
</script>

<style scoped>
.kh-photo {
  position: relative;
}

.kh-photo-move {
  position: absolute;
  bottom: 2px;
  left: 0;
}

.kh-photo-remove {
  position: absolute;
  top: 4px;
  right: 4px;
  width: 44px;
  height: 44px;
}
</style>
