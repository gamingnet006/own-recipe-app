<template>
  <div v-if="value && value.length > 0">
    <div
      v-if="!isCookMode"
      class="d-flex justify-start"
    >
      <h2 class="mt-1 text-h5 font-weight-medium opacity-80">
        {{ $t("recipe.ingredients") }}
      </h2>
      <AppButtonCopy
        btn-class="ml-auto"
        :copy-text="ingredientCopyText"
      />
    </div>
    <!-- KH: kh-ingredient-rows draws the thin lines between the rows -->
    <div class="kh-ingredient-rows" :class="{ 'kh-ingredient-rows--headed': firstGroupHeading || showTitleEditor[0] }">
      <div
        v-for="(ingredient, index) in value"
        :key="'ingredient' + index"
      >
        <!-- KH: section headings bold ("Für den Boden"), class kh-ingredient-title; the first group gets the recipe's name (firstTitle) once a later one has a title -->
        <h3
          v-if="index === 0 && firstGroupHeading"
          class="mt-4 mb-1 kh-ingredient-title"
        >
          {{ firstTitle }}
        </h3>
        <h3
          v-if="showTitleEditor[index]"
          class="mt-4 mb-1 kh-ingredient-title"
        >
          <!-- KH: "für 6 Portionen" in the title follows the chosen servings (v1.3) -->
          {{ scaleTitle(ingredient.title ?? "", scale, $i18n.locale) }}
        </h3>
        <v-list-item
          density="compact"
          class="px-0 py-1 ingredient-list-item"
          :class="{ 'kh-ingredient-used': isHighlighted(index) }"
          @click.stop="toggleChecked(index)"
        >
          <template #prepend>
            <v-checkbox
              :model-value="isChecked(index)"
              :aria-label="parseIngredientText(ingredient, scale, false)"
              hide-details
              class="pt-0 mt-0"
              color="secondary"
              density="comfortable"
              @click.stop
              @update:model-value="setChecked(index, !!$event)"
            />
          </template>
          <v-list-item-title>
            <!-- KH: amount and food in two columns -->
            <RecipeIngredientListItem
              :ingredient="ingredient"
              :scale="scale"
              show-substitutions
              columns
            />
          </v-list-item-title>
        </v-list-item>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import RecipeIngredientListItem from "./RecipeIngredientListItem.vue";
import { useSessionStorage } from "@vueuse/core";
import { useIngredientTextParser } from "~/composables/recipes";
import type { RecipeIngredient } from "~/lib/api/types/recipe";
import { scaleTitle } from "~~/kh/app/lib/amounts"; // KH: servings in section titles (v1.3)

interface Props {
  value?: RecipeIngredient[];
  scale?: number;
  isCookMode?: boolean;
  storageKey?: string;
  highlightIds?: string[]; // KH: ingredients the current cook step uses (D74)
  firstTitle?: string; // KH: heading of the untitled first group when later groups have titles (the recipe's name)
}
const props = withDefaults(defineProps<Props>(), {
  value: () => [],
  scale: 1,
  isCookMode: false,
  storageKey: undefined,
  highlightIds: () => [],
  firstTitle: "",
});

const { parseIngredientText } = useIngredientTextParser();

function validateTitle(title?: string | null) {
  return !(title === undefined || title === "" || title === null);
}

const transientChecked = ref<Record<string, boolean>>({});
const sessionChecked = props.storageKey
  ? useSessionStorage<Record<string, boolean>>(props.storageKey, {})
  : null;
const showTitleEditor = computed(() => props.value.map(x => validateTitle(x.title)));

// KH: the ingredients before the first titled section would have no heading of their own
const firstGroupHeading = computed(
  () => !!props.firstTitle && !showTitleEditor.value[0] && showTitleEditor.value.some(Boolean),
);

const ingredientCopyText = computed(() => {
  const components: string[] = [];
  props.value.forEach((ingredient) => {
    if (ingredient.title) {
      if (components.length) {
        components.push("");
      }

      components.push(`[${ingredient.title}]`);
    }

    components.push(parseIngredientText(ingredient, props.scale, false));
  });

  return components.join("\n");
});

// KH: marks the ingredients of the current cook step (D74)
function isHighlighted(index: number) {
  const referenceId = props.value[index]?.referenceId;
  return !!referenceId && props.highlightIds.includes(referenceId);
}

function toggleChecked(index: number) {
  setChecked(index, !isChecked(index));
}

function checkedState() {
  return sessionChecked?.value ?? transientChecked.value;
}

function checkedKey(index: number) {
  const referenceId = props.value[index]?.referenceId;
  return referenceId ? `ref:${referenceId}` : `idx:${index}`;
}

function isChecked(index: number) {
  return !!checkedState()[checkedKey(index)];
}

function setChecked(index: number, value: boolean) {
  const state = checkedState();
  state[checkedKey(index)] = value;

  if (sessionChecked) {
    sessionChecked.value = { ...state };
  }
  else {
    transientChecked.value = { ...state };
  }
}
</script>

<style>
.dense-markdown p {
  margin: auto !important;
}

/* vuetify clips both of these, which would swallow the substitution button's tap target
   where it reaches past the line of text */
.ingredient-list-item .v-list-item__content,
.ingredient-list-item .v-list-item-title {
  overflow: visible;
}

.ingredient-list-item {
  align-items: flex-start;
}

/* KH: a section heading ("Für den Boden") stands out from the lines under it */
.kh-ingredient-title {
  font-weight: 700;
  font-size: 1.05rem;
}

/* KH: roomy rows with a thin line between them, in the theme's divider colour. The container's top line is left out
   when a heading opens the list, so heading and line never double up. */
.kh-ingredient-rows {
  border-top: thin solid rgba(var(--v-border-color), var(--v-border-opacity));
}

.kh-ingredient-rows--headed {
  border-top: 0;
}

/* KH: equal space above and below the text: no minimum height from Vuetify, and a checkbox exactly one text line
   high, so one-line and multi-line rows sit in the middle between their lines */
.kh-ingredient-rows .ingredient-list-item {
  min-height: 0 !important;
  padding-top: 12px !important;
  padding-bottom: 12px !important;
  border-bottom: thin solid rgba(var(--v-border-color), var(--v-border-opacity));
}

/* KH: the ingredients the current cook step uses (D74) */
.kh-ingredient-used {
  background: rgba(var(--v-theme-primary), 0.14);
  border-radius: 8px;
}

.ingredient-list-item .v-list-item__prepend,
.ingredient-list-item .v-list-item__content {
  align-self: flex-start;
}

/* KH: the checkbox is as high as one line of text (24px) and starts at the row's text */
.ingredient-list-item .v-list-item__prepend .v-input,
.ingredient-list-item .v-selection-control {
  min-height: 24px;
  height: 24px;
  margin: 0;
}
</style>
