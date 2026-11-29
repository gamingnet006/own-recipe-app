<!-- KH: the chapters of the book (D99): rename, own picture, remove an empty one, add one; each recipe in exactly one
chapter, movable to another; "+ Rezept hinzufügen" brings a recipe of the group into a chapter (and the cookbook). -->
<template>
  <div>
    <v-card v-for="chapter in chapters" :key="chapter.id" variant="tonal" class="pa-3 mb-3">
      <div class="d-flex align-center ga-2">
        <v-text-field
          :model-value="chapter.name"
          :label="$t('kh.book.chapter-name')"
          :maxlength="CHAPTER_NAME_MAX"
          density="compact"
          hide-details
          @update:model-value="rename(chapter.id, $event)"
        />
        <v-btn
          v-if="!chapter.recipes.length"
          icon
          variant="text"
          size="small"
          :aria-label="$t('kh.book.chapter-remove')"
          @click="removeChapter(chapter.id)"
        >
          <v-icon :icon="$globals.icons.delete" />
        </v-btn>
      </div>
      <p class="text-caption text-medium-emphasis mt-2 mb-1">
        {{ $t("kh.book.chapter-image") }}
      </p>
      <KhBookImageField
        :cookbook-id="cookbookId"
        :name="`chapter-${chapter.id}`"
        :has="chapter.image"
        :version="imageVersion"
        :disabled="!canSave"
        @changed="setImage(chapter.id, $event)"
      />
      <KhBookRecipeRow
        v-for="slug in chapter.recipes"
        :key="slug"
        v-model:settings="settings"
        v-model:flags="flags"
        :recipe="bySlug.get(slug)!"
        book
        :chapters="chapters"
        :chapter-id="chapter.id"
        @move="move(slug, $event)"
      />
      <p v-if="!chapter.recipes.length" class="text-body-2 text-medium-emphasis">
        {{ $t("kh.book.chapter-empty") }}
      </p>
      <v-btn v-if="canAdd" variant="text" color="primary" :prepend-icon="$globals.icons.createAlt" @click="adding = chapter.id">
        {{ $t("kh.book.add-recipe") }}
      </v-btn>
    </v-card>
    <v-btn variant="outlined" color="primary" block :prepend-icon="$globals.icons.createAlt" @click="addChapter">
      {{ $t("kh.book.chapter-add") }}
    </v-btn>
    <KhBookAddRecipe
      :model-value="!!adding"
      :exclude="recipes.map(recipe => recipe.slug ?? '')"
      @update:model-value="adding = $event ? adding : ''"
      @pick="emit('add-recipe', { slug: $event, chapterId: adding })"
    />
  </div>
</template>

<script setup lang="ts">
import KhBookAddRecipe from "./KhBookAddRecipe.vue";
import KhBookImageField from "./KhBookImageField.vue";
import KhBookRecipeRow from "./KhBookRecipeRow.vue";
import type { KhBookChapter, KhBookSettings, KhRecipeFlags } from "../lib/api/books";
import { chapterId, editableChapters } from "../lib/book-pages";
import type { RecipeOut } from "~/lib/api/types/recipe";

const CHAPTER_NAME_MAX = 80; // as the server takes it

const props = defineProps<{
  recipes: RecipeOut[];
  cookbookId: string;
  /** The household may change the book. */
  canSave: boolean;
  /** Recipes can be added: the cookbook is one category the household may change. */
  canAdd: boolean;
}>();
const settings = defineModel<KhBookSettings>("settings", { required: true });
const flags = defineModel<Record<string, KhRecipeFlags>>("flags", { required: true });
const imageVersion = defineModel<number>("imageVersion", { required: true });
const emit = defineEmits<{ "add-recipe": [{ slug: string; chapterId: string }] }>();

const i18n = useI18n();
const { $globals } = useNuxtApp();
const adding = ref(""); // the chapter "+ Rezept hinzufügen" was tapped in

const chapters = computed(() => editableChapters(props.recipes, settings.value, i18n.t("kh.book.chapter-other")));
const bySlug = computed(() => new Map(props.recipes.map(recipe => [recipe.slug ?? "", recipe])));

/** Stores the chapters as they are now: the first change turns the chapters from the categories into own ones. */
function save(change: (list: KhBookChapter[]) => KhBookChapter[]) {
  settings.value = { ...settings.value, chapters: change(chapters.value.map(chapter => ({ ...chapter, recipes: [...chapter.recipes] }))) };
}

const rename = (id: string, name: string) => save(list => list.map(chapter => (chapter.id === id ? { ...chapter, name } : chapter)));
const setImage = (id: string, image: boolean) => {
  save(list => list.map(chapter => (chapter.id === id ? { ...chapter, image } : chapter)));
  imageVersion.value++;
};
const removeChapter = (id: string) => save(list => list.filter(chapter => chapter.id !== id));

function addChapter() {
  const name = i18n.t("kh.book.chapter-new");
  save(list => [...list, { id: chapterId(name, list.map(chapter => chapter.id)), name, image: false, recipes: [] }]);
}

/** Moves the recipe SLUG to the end of the chapter TO. */
function move(slug: string, to: string) {
  save(list => list.map(chapter => ({
    ...chapter,
    recipes: chapter.id === to ? [...chapter.recipes.filter(own => own !== slug), slug] : chapter.recipes.filter(own => own !== slug),
  })));
}
</script>
