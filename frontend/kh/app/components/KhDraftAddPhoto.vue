<!-- KH: adds photos to a draft while it is reviewed: the one a shared note came without, or a picture of the finished dish.
Chosen from the photos, or pasted, because a photo inside a note can be copied there but is not among the photos. -->
<template>
  <div class="d-flex flex-wrap ga-2">
    <v-btn variant="tonal" :loading="sending" :prepend-icon="$globals.icons.createAlt" @click="picker?.click()">
      {{ $t("kh.drafts.add-photos") }}
    </v-btn>
    <v-btn v-if="pastable" variant="tonal" :disabled="sending" :prepend-icon="$globals.icons.contentPaste" @click="paste">
      {{ $t("kh.drafts.paste-photo") }}
    </v-btn>
    <!-- No capture attribute: iOS then offers the camera and the photo library -->
    <input
      ref="picker"
      type="file"
      accept="image/*"
      multiple
      hidden
      @change="choose"
    >
  </div>
</template>

<script setup lang="ts">
import type { KhDraft } from "../lib/api/drafts";
import { errorText, requestError, useKhDraftsApi } from "../composables/use-kh-drafts";
import { useKhPaste } from "../composables/use-kh-paste";
import { canPaste, clipboardImage } from "../lib/clipboard";
import { alert } from "~/composables/use-toast";

const props = defineProps<{ draftId: string }>();
const emit = defineEmits<{ added: [draft: KhDraft] }>();

const i18n = useI18n();
const api = useKhDraftsApi();
const fromClipboard = useKhPaste();
const picker = ref<HTMLInputElement | null>(null);
const pastable = ref(false);
const sending = ref(false);
onMounted(() => (pastable.value = canPaste("image")));

/** Sends the chosen photos. */
async function choose(event: Event) {
  const input = event.target as HTMLInputElement;
  const chosen = Array.from(input.files ?? []);
  input.value = ""; // so the same photo can be chosen again
  if (chosen.length) await send(chosen);
}

/** Sends the picture on the clipboard. */
async function paste() {
  const image = await fromClipboard(clipboardImage, "kh.drafts.paste-no-image");
  if (image) await send([image]);
}

/** Adds the photos to the draft and hands the page the draft as the server has it now. */
async function send(photos: File[]) {
  sending.value = true;
  const { data, error } = await api.addOriginals(props.draftId, photos);
  sending.value = false;
  if (data) emit("added", data);
  else alert.error(errorText(requestError(error).code, i18n.t));
}
</script>
