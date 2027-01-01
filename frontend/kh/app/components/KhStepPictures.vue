<!-- KH: the pictures of one step (D120), in the editor and in cook mode: a button, and the window to add an own photo or a
drawing from the small collection or to take a picture off. The parent does the rest: the editor keeps it until "Save",
cook mode saves at once. -->
<template>
  <div class="d-flex flex-wrap align-center ga-2">
    <template v-if="previews">
      <img v-for="tag in pictures" :key="tag" :src="pictureAttribute(tag, 'src')" :alt="nameOf(tag)" class="kh-thumb">
    </template>
    <v-btn
      variant="tonal"
      size="large"
      :loading="busy"
      :disabled="!online"
      :prepend-icon="$globals.icons.fileImage"
      @click="open = true"
    >
      {{ pictures.length ? $t("kh.step-pictures.change") : $t("kh.step-pictures.add") }}
    </v-btn>
    <BaseDialog
      v-model="open"
      :title="$t('kh.step-pictures.title')"
      :icon="$globals.icons.fileImage"
      :cancel-text="$t('general.close')"
      width="100%"
      max-width="640"
      disable-submit-on-enter
      @close="asking = null"
    >
      <div class="pa-4 d-flex flex-column ga-5">
        <section v-if="pictures.length">
          <h3 class="text-title-medium mb-2">
            {{ $t("kh.step-pictures.here") }}
          </h3>
          <div v-for="tag in pictures" :key="tag" class="d-flex flex-wrap align-center ga-3 mb-2">
            <img :src="pictureAttribute(tag, 'src')" alt="" class="kh-thumb">
            <template v-if="asking === tag">
              <span class="flex-1-1" role="alert">{{ $t("kh.step-pictures.remove-photo") }}</span>
              <v-btn variant="text" size="large" @click="asking = null">
                {{ $t("general.cancel") }}
              </v-btn>
              <v-btn color="error" size="large" @click="remove(tag)">
                {{ $t("kh.step-pictures.remove") }}
              </v-btn>
            </template>
            <template v-else>
              <span class="flex-1-1">{{ nameOf(tag) }}</span>
              <v-btn variant="text" color="error" size="large" @click="isDrawing(tag) ? remove(tag) : (asking = tag)">
                {{ $t("kh.step-pictures.remove") }}
              </v-btn>
            </template>
          </div>
        </section>
        <v-btn block size="large" color="primary" :prepend-icon="$globals.icons.fileImage" @click="picker?.click()">
          {{ $t("kh.step-pictures.choose") }}
        </v-btn>
        <!-- No capture attribute: iOS then offers the camera and the photo library -->
        <input ref="picker" type="file" accept="image/*" hidden @change="choose">
        <section v-for="part in parts" :key="part.name" :class="`kh-${part.name}`">
          <h3 class="text-title-medium mb-2">
            {{ $t(`kh.step-pictures.${part.name}`) }}
          </h3>
          <div class="kh-tiles">
            <button v-for="key in part.keys" :key="key" type="button" class="kh-tile text-body-medium" @click="add(key)">
              <img :src="drawingSource(key)" alt="">
              {{ $t(`kh.step-pictures.drawings.${key}.name`) }}
            </button>
          </div>
        </section>
      </div>
    </BaseDialog>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import { useKhOnline } from "../composables/use-kh-connection";
import { DRAWINGS, drawingSource, drawingTag, suggestedDrawings } from "../lib/step-drawings";
import { isDrawing, pictureAttribute, splitPictures } from "../lib/step-pictures";

const props = defineProps<{ text: string; busy?: boolean; previews?: boolean }>();
const emit = defineEmits<{ add: [tag: string]; photo: [file: File]; remove: [tag: string] }>();

const { t } = useI18n();
const online = useKhOnline(); // a picture needs the server
const open = ref(false);
const picker = ref<HTMLInputElement | null>(null);
const asking = ref<string | null>(null); // the photo whose "Remove" was tapped once
const pictures = computed(() => splitPictures(props.text).pictures);

/** The drawings on offer: those that fit the step's words, then the others; none the step has already. */
const parts = computed(() => {
  const here = pictures.value.map(tag => pictureAttribute(tag, "src"));
  const free = DRAWINGS.map(drawing => drawing.key).filter(key => !here.includes(drawingSource(key)));
  const fits = suggestedDrawings(props.text);
  return [
    { name: "fitting", keys: free.filter(key => fits.includes(key)) },
    { name: "all", keys: free.filter(key => !fits.includes(key)) },
  ].filter(part => part.keys.length);
});

/** What a picture is called here: a drawing by its name, a photo has none. */
const nameOf = (tag: string) => (isDrawing(tag) ? pictureAttribute(tag, "alt") : t("kh.step-pictures.own"));

/** Gives the drawing KEY to the step, with its name and tip in the reader's language. */
function add(key: string) {
  open.value = false;
  emit("add", drawingTag(key, t(`kh.step-pictures.drawings.${key}.name`), t(`kh.step-pictures.drawings.${key}.tip`)));
}

/** Hands the chosen photo to the parent, which uploads it. */
function choose(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = ""; // so the same photo can be chosen again
  if (!file) return;
  open.value = false;
  emit("photo", file);
}

/** Takes the picture off the step. */
function remove(tag: string) {
  asking.value = null;
  emit("remove", tag);
}
</script>

<style scoped>
.kh-thumb {
  width: 96px;
  height: 72px;
  object-fit: cover;
  border-radius: 8px;
  border: 1px solid rgba(var(--v-theme-on-surface), 0.12);
}

.kh-tiles {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(104px, 1fr));
  gap: 8px;
}

/* White with dark words in the dark theme too, like the drawing at the step (kh-step-pictures.css) */
.kh-tile {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 0 4px 8px;
  overflow: hidden;
  border: 1px solid rgba(var(--v-theme-on-surface), 0.16);
  border-radius: 12px;
  background: #fff;
  color: #1d1f1d;
}

.kh-tile img {
  display: block;
  width: 100%;
  margin-bottom: 6px;
}

.kh-tile:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary));
  outline-offset: 2px;
}
</style>
