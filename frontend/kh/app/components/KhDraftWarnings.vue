<!-- KH: the hints on a draft: possible duplicates (phase 2), each linking to the recipe or the other draft it may
repeat, and what looks wrong in it (D39), as text. Names come from recipes and drafts, so they are shown as text only.
Ingredients that no step uses are one line with a count and a list behind a toggle; a hint about a line or the
steps is a button that jumps there (emits `jump`) when RECIPE is given. -->
<template>
  <v-alert type="warning" variant="tonal" density="compact">
    <div v-for="(warning, index) in rest" :key="index">
      <button
        v-if="jumpFor(warning)"
        type="button"
        class="kh-warning-jump"
        @click="emit('jump', jumpFor(warning)!)"
      >
        <i18n-t :keypath="`kh.drafts.warning.${warning.kind}`" tag="span">
          <template #name>
            {{ warning.name }}
          </template>
        </i18n-t>
      </button>
      <i18n-t v-else :keypath="`kh.drafts.warning.${warning.kind}`" tag="span">
        <template #name>
          <NuxtLink v-if="warningTarget(warning, groupSlug)" :to="warningTarget(warning, groupSlug)">
            {{ warning.name || t("kh.drafts.another-draft") }}
          </NuxtLink>
          <span v-else>{{ warning.name }}</span>
        </template>
      </i18n-t>
    </div>
    <div v-if="unused.length">
      <span>{{ t("kh.drafts.warning-group.unused", { n: unused.length }, unused.length) }}</span>
      <v-btn size="small" variant="text" :aria-expanded="open" @click="open = !open">
        {{ open ? t("kh.drafts.warning-group.hide") : t("kh.drafts.warning-group.show") }}
      </v-btn>
      <ul v-if="open" class="ml-5">
        <li v-for="(warning, index) in unused" :key="index">
          <button v-if="jumpFor(warning)" type="button" class="kh-warning-jump" @click="emit('jump', jumpFor(warning)!)">
            {{ warning.name }}
          </button>
          <span v-else>{{ warning.name }}</span>
        </li>
      </ul>
    </div>
  </v-alert>
</template>

<script setup lang="ts">
import { useI18n } from "vue-i18n";
import type { KhDraftWarning } from "../lib/api/drafts";
import { warningTarget } from "../composables/use-kh-drafts";
import { groupWarnings, jumpTarget, type KhJump, type KhLineLike } from "../lib/draft-edit";

const props = defineProps<{ warnings: KhDraftWarning[]; recipe?: { recipeIngredient?: KhLineLike[] } }>();
const emit = defineEmits<{ jump: [target: KhJump] }>();
const { t } = useI18n();

const route = useRoute();
const groupSlug = computed(() => route.params.groupSlug as string);
const open = ref(false);
const grouped = computed(() => groupWarnings(props.warnings));
const unused = computed(() => grouped.value.unused);
const rest = computed(() => grouped.value.rest);

/** Where a hint leads in the review, none without a recipe to look in. */
function jumpFor(warning: KhDraftWarning): KhJump | null {
  return props.recipe ? jumpTarget(props.recipe, warning) : null;
}
</script>

<style scoped>
.kh-warning-jump {
  background: none;
  border: 0;
  color: inherit;
  font: inherit;
  padding: 0;
  text-align: start;
  text-decoration: underline dotted;
  text-underline-offset: 3px;
  cursor: pointer;
}
</style>
