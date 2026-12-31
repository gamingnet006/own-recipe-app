<!-- KH: who added the recipe, in brackets behind its name (cards and recipe page); only for the own group. -->
<template>
  <span v-if="name" :title="$t('kh.recipe.added-by', { name })">({{ name }})</span>
</template>

<script setup lang="ts">
import { useKhAddedBy } from "../composables/use-kh-added-by";

const props = defineProps<{ recipeId: string }>();

const name = useKhAddedBy(() => props.recipeId);
</script>
