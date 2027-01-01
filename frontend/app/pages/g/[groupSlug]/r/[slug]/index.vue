<template>
  <div>
    <RecipePage
      v-if="recipe"
      v-model="recipe"
    />
  </div>
</template>

<script setup lang="ts">
import { whenever } from "@vueuse/core";
import { useLoggedInState } from "~/composables/use-logged-in-state";
import { useAsyncKey } from "~/composables/use-utils";
import RecipePage from "~/components/Domain/Recipe/RecipePage/RecipePage.vue";
import { usePublicExploreApi } from "~/composables/api/api-client";
import { useRecipe } from "~/composables/recipes";
import type { RecipeOut } from "~/lib/api/types/recipe";
import { useKhFreshRecipe } from "~~/kh/app/composables/use-kh-fresh-recipe"; // KH: explicit, vitest has no Nuxt auto-imports

const auth = useMealieAuth();
const { isOwnGroup } = useLoggedInState();
const route = useRoute();
const title = ref(route.meta?.title as string || "");
useSeoMeta({ title });

const router = useRouter();
const slug = route.params.slug as string;

const recipe = ref<RecipeOut | null>(null);
function loadRecipe() {
  const { recipe: data, fetchRecipe } = useRecipe(slug, false);
  watch(data, (value) => {
    recipe.value = value;
  });
  // KH: the editor opens only with the recipe as the server has it now (D94); without an answer the recipe shows instead
  const khFresh = useKhFreshRecipe();
  onMounted(async () => {
    if (route.query.edit === "true") {
      data.value = await khFresh(slug);
      if (data.value) return;
      await router.replace({ query: { ...route.query, edit: undefined } });
    }
    fetchRecipe();
  });
}

async function loadPublicRecipe() {
  const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");
  const api = usePublicExploreApi(groupSlug.value);
  const { data } = await useAsyncData(useAsyncKey(), async () => {
    const { data, error } = await api.explore.recipes.getOne(slug);
    if (error) {
      console.error("error loading recipe -> ", error);
      router.push({ path: `/g/${groupSlug.value}`, query: { redirect: route.fullPath } });
    }

    return data;
  });
  recipe.value = data.value;
}

if (isOwnGroup.value) {
  loadRecipe();
}
else {
  onMounted(loadPublicRecipe);
}

whenever(
  () => recipe.value,
  () => {
    if (recipe.value && recipe.value.name) {
      title.value = recipe.value.name;
    }
  },
);
</script>
