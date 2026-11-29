<!-- KH: wraps a step text so that a tap on a photo in it opens Mealie's lightbox at that photo (recipe page, cook mode). -->
<template>
  <div ref="root" class="kh-step-photos" @click.capture="onClick">
    <slot />
    <RecipeImageLightbox v-if="open" v-model="open" v-model:index="index" :items="items" />
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { stepPhotoTap } from "../lib/step-images";
import RecipeImageLightbox from "~/components/Domain/Recipe/RecipeImageLightbox.vue";
import type { LightboxItem } from "~/composables/recipe-page/use-recipe-lightbox-items";

const root = ref<HTMLElement>();
const open = ref(false);
const items = ref<LightboxItem[]>([]);
const index = ref(0);

/** Opens the viewer for a tapped photo; the tap goes no further (a step is not ticked off by it). */
function onClick(event: MouseEvent) {
  const tap = root.value && stepPhotoTap(event.target, root.value);
  if (!tap) return;
  event.stopPropagation();
  items.value = tap.items;
  index.value = tap.index;
  open.value = true;
}
</script>

<style scoped>
.kh-step-photos :deep(img) {
  cursor: zoom-in;
}
</style>
