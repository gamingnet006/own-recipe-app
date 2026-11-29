<!-- KH: one recipe in the book editor (D43, D99): in the book or not, its layout, its chapter, the photo, the
"photo is ours" mark and its servings. -->
<template>
  <v-card variant="outlined" class="pa-3 mb-2">
    <div class="d-flex align-center ga-3">
      <v-avatar rounded="lg" size="40" color="surface-variant">
        <v-img v-if="recipe.image" :src="recipeTinyImage(recipe.id, recipe.image)" cover />
      </v-avatar>
      <div class="text-body-1 font-weight-medium flex-grow-1">
        {{ recipe.name }}
      </div>
      <v-switch
        v-if="book"
        :model-value="own.include"
        color="primary"
        :aria-label="$t('kh.book.in-book')"
        hide-details
        density="compact"
        class="flex-grow-0"
        @update:model-value="change({ include: !!$event })"
      />
    </div>
    <div v-if="book" class="d-flex flex-wrap ga-2 mt-2">
      <v-select
        :model-value="own.layout ?? 'default'"
        :items="layouts"
        :label="$t('kh.book.layout')"
        density="compact"
        hide-details
        class="kh-row-select"
        @update:model-value="change({ layout: $event })"
      />
      <v-select
        v-if="chapters?.length"
        :model-value="chapterId"
        :items="chapters"
        item-title="name"
        item-value="id"
        :label="$t('kh.book.chapter')"
        density="compact"
        hide-details
        class="kh-row-select"
        @update:model-value="emit('move', $event)"
      />
    </div>
    <v-expansion-panels variant="accordion" class="mt-2">
      <v-expansion-panel :title="$t('kh.book.photo-servings')" elevation="0">
        <v-expansion-panel-text>
          <v-switch
            :model-value="own.photo && ownPhoto"
            color="primary"
            :label="$t('kh.book.with-photo')"
            :disabled="!ownPhoto || !recipe.image"
            hide-details
            @update:model-value="change({ photo: !!$event })"
          />
          <v-switch
            :model-value="ownPhoto"
            color="primary"
            :label="$t('kh.book.own-photo')"
            :hint="$t('kh.book.own-photo-hint')"
            persistent-hint
            @update:model-value="setOwnPhoto(!!$event)"
          />
          <v-text-field
            :model-value="own.servings ?? ''"
            type="number"
            min="1"
            :label="$t('kh.book.servings')"
            :placeholder="String(recipe.recipeServings ?? '')"
            class="mt-2"
            hide-details
            @update:model-value="change({ servings: servingsOf($event) })"
          />
        </v-expansion-panel-text>
      </v-expansion-panel>
    </v-expansion-panels>
  </v-card>
</template>

<script setup lang="ts">
import { KhBooksApi, type KhBookRecipeSettings, type KhBookSettings, type KhRecipeFlags } from "../lib/api/books";
import { recipeSettings, withRecipe } from "../lib/book";
import { useStaticRoutes } from "~/composables/api";
import { useRequests } from "~/composables/api/api-client";
import { alert } from "~/composables/use-toast";
import type { RecipeOut } from "~/lib/api/types/recipe";

const props = defineProps<{
  recipe: RecipeOut;
  /** A book (switch, layout, chapter) rather than a single recipe card. */
  book: boolean;
  /** The chapters it can move to, and the one it is in. */
  chapters?: { id: string; name: string }[];
  chapterId?: string;
}>();
const emit = defineEmits<{ move: [chapterId: string] }>();
const settings = defineModel<KhBookSettings>("settings", { required: true });
const flags = defineModel<Record<string, KhRecipeFlags>>("flags", { required: true });

const i18n = useI18n();
const { recipeTinyImage } = useStaticRoutes();
const books = new KhBooksApi(useRequests());

const slug = computed(() => props.recipe.slug ?? "");
const own = computed(() => recipeSettings(settings.value, slug.value));
const ownPhoto = computed(() => !!flags.value[slug.value]?.ownPhoto);
const layouts = computed(() => [
  { title: i18n.t("kh.book.layout-default"), value: "default" },
  { title: i18n.t("kh.book.layout-spread"), value: "spread" },
  { title: i18n.t("kh.book.layout-top"), value: "top" },
  { title: i18n.t("kh.book.layout-text"), value: "text" },
]);

/** Changes this recipe's settings. */
function change(patch: Partial<KhBookRecipeSettings>) {
  settings.value = withRecipe(settings.value, slug.value, patch);
}

/** The servings typed in the field; empty or not a positive number means the recipe's own. */
function servingsOf(value: string | number | null): number | null {
  const servings = Number(value);
  return value !== "" && value !== null && servings > 0 ? servings : null;
}

/** Sets the "photo is ours" flag on the server first; a refusal says so and leaves the switch as it was. */
async function setOwnPhoto(value: boolean) {
  const { error } = await books.putFlags(slug.value, value);
  if (error) {
    alert.error(i18n.t(error.response?.status === 403 ? "kh.book.flag-forbidden" : "kh.book.save-failed"));
    return;
  }
  flags.value = { ...flags.value, [slug.value]: { ownPhoto: value } };
  if (!value) change({ photo: false });
}
</script>

<style scoped>
.kh-row-select {
  flex: 1 1 160px;
  min-width: 0;
}
</style>
