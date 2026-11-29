<!-- KH: "+ Rezept hinzufügen" in the book editor (D99): every recipe of the group that is not in the book, with a
search by title on top; the list stays scrollable without typing. -->
<template>
  <BaseDialog v-model="open" :title="$t('kh.book.add-recipe')" :icon="$globals.icons.search">
    <v-card-text>
      <v-text-field
        id="kh-book-add-search"
        v-model="query"
        :label="$t('kh.book.add-search')"
        :prepend-inner-icon="$globals.icons.search"
        variant="outlined"
        density="comfortable"
        clearable
        autofocus
        hide-details
        class="mb-2"
      />
      <p class="text-caption text-medium-emphasis mb-2">
        {{ $t("kh.book.add-hint") }}
      </p>
      <v-progress-linear v-if="loading" indeterminate />
      <v-list v-else class="kh-add-list" density="compact">
        <v-list-item
          v-for="recipe in shown"
          :key="recipe.slug ?? ''"
          :title="recipe.name ?? ''"
          :subtitle="recipe.recipeCategory?.[0]?.name ?? ''"
          @click="pick(recipe)"
        />
        <v-list-item v-if="!shown.length" :title="$t(candidates.length ? 'kh.book.add-none' : 'kh.book.add-all-in')" disabled />
      </v-list>
    </v-card-text>
  </BaseDialog>
</template>

<script setup lang="ts">
import { recipesToAdd } from "../lib/book-pages";
import { useUserApi } from "~/composables/api";
import type { RecipeSummary } from "~/lib/api/types/recipe";

// EXCLUDE: the slugs already in the book
const props = defineProps<{ exclude: string[] }>();
const open = defineModel<boolean>({ required: true });
const emit = defineEmits<{ pick: [slug: string] }>();

const { $globals } = useNuxtApp();
const query = ref("");
const loading = ref(false);
const all = ref<RecipeSummary[]>([]);

const candidates = computed(() => recipesToAdd(all.value, props.exclude, ""));
const shown = computed(() => recipesToAdd(all.value, props.exclude, query.value ?? ""));

// the group's recipes are read when the dialog opens, so a recipe saved meanwhile is there
watch(open, async (on) => {
  if (!on) return;
  query.value = "";
  loading.value = true;
  const { data } = await useUserApi().recipes.getAll(1, -1, { orderBy: "name", orderDirection: "asc" });
  all.value = data?.items ?? [];
  loading.value = false;
});

function pick(recipe: RecipeSummary) {
  emit("pick", recipe.slug ?? "");
  open.value = false;
}
</script>

<style scoped>
.kh-add-list {
  max-height: 50vh;
  overflow-y: auto;
}
</style>
