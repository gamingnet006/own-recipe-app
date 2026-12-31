<!-- KH: the person's favorites on a page of their own (D116), so that the bar at the bottom can hold a tab for them. Mealie
only filters its start page, which would then open with that filter again as the last search. -->
<template>
  <v-container>
    <RecipeCardSection
      :icon="$globals.icons.heart"
      :title="$t('general.favorites')"
      :recipes="recipes"
      :query="query"
      @replace-recipes="show"
      @append-recipes="appendRecipes"
      @item-selected="(item, type) => router.push(`/g/${route.params.groupSlug}?${type}=${item.id}`)"
    />
    <div v-if="empty" class="text-center text-medium-emphasis py-8">
      {{ $t(online ? "kh.favorites.empty" : "kh.connection.needs") }}
    </div>
  </v-container>
</template>

<script setup lang="ts">
import RecipeCardSection from "~/components/Domain/Recipe/RecipeCardSection.vue";
import { useLazyRecipes } from "~/composables/recipes";
import { getFavoritesRoute } from "~/composables/use-recipe-explorer-search";
import type { RecipeSummary } from "~/lib/api/types/recipe";
import { useKhOnline } from "../../../composables/use-kh-connection";

definePageMeta({
  middleware: ["auth", "group-only"],
});

const i18n = useI18n();
const route = useRoute();
const router = useRouter();
const auth = useMealieAuth();
const { recipes, replaceRecipes, appendRecipes } = useLazyRecipes();

const query = computed(() => getFavoritesRoute("", auth.user.value?.id ?? "").query); // Mealie's own filter for them
const empty = ref(false);
const online = useKhOnline(); // without a connection an empty answer does not mean that there are none

/** Shows the first cards of an answer, or how to add a favorite when there are none. */
function show(list: RecipeSummary[]) {
  replaceRecipes(list);
  empty.value = !list.length;
}

useSeoMeta({ title: () => i18n.t("general.favorites") });
</script>
