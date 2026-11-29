<!-- KH: an own picture of the book (D99): cover, back or a chapter. Shows the picture small when there is one, lets
the household choose another or remove it; the upload is checked on the server like a draft photo. -->
<template>
  <div class="d-flex align-center flex-wrap ga-2 mb-2">
    <v-avatar v-if="has" rounded="lg" size="48" color="surface-variant">
      <v-img :src="bookImageUrl(cookbookId, name, version)" cover />
    </v-avatar>
    <v-btn
      variant="tonal"
      size="small"
      :loading="busy"
      :disabled="disabled"
      :prepend-icon="$globals.icons.fileImage"
      @click="input?.click()"
    >
      {{ $t(has ? "kh.book.image-change" : "kh.book.image-choose") }}
    </v-btn>
    <v-btn v-if="has" variant="text" size="small" :disabled="disabled" @click="remove">
      {{ $t("kh.book.image-remove") }}
    </v-btn>
    <input ref="input" type="file" accept="image/*" hidden @change="upload">
  </div>
</template>

<script setup lang="ts">
import { KhBooksApi, bookImageUrl, type KhBookImageName } from "../lib/api/books";
import { useRequests } from "~/composables/api/api-client";
import { alert } from "~/composables/use-toast";

const props = defineProps<{ cookbookId: string; name: KhBookImageName; has: boolean; version: number; disabled?: boolean }>();
const emit = defineEmits<{
  /** The picture was stored (true) or removed (false). */
  changed: [has: boolean];
}>();

const i18n = useI18n();
const { $globals } = useNuxtApp();
const api = new KhBooksApi(useRequests());
const input = ref<HTMLInputElement | null>(null);
const busy = ref(false);

async function upload(event: Event) {
  const target = event.target as HTMLInputElement;
  const file = target.files?.[0];
  target.value = ""; // the same file can be chosen again
  if (!file) return;
  busy.value = true;
  const { error } = await api.putImage(props.cookbookId, props.name, file);
  busy.value = false;
  if (error) alert.error(i18n.t("kh.book.image-failed"));
  else emit("changed", true);
}

async function remove() {
  const { error } = await api.deleteImage(props.cookbookId, props.name);
  if (error) alert.error(i18n.t("kh.book.save-failed"));
  else emit("changed", false);
}
</script>
