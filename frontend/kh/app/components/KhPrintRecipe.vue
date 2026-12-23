<!-- KH: one recipe on a page of the book (D43, D99): its QR code (D115), number, name, servings and times, description,
the photo above it when its layout says so, ingredients and steps scaled to the book's servings, notes. -->
<template>
  <article class="kh-recipe">
    <div v-if="qr" class="kh-qr">
      <svg :viewBox="`0 0 ${qr.size} ${qr.size}`" role="img" :aria-label="$t('kh.book.qr-label', { name: entry.recipe.name })">
        <path :d="qr.path" />
      </svg>
      {{ $t("kh.book.qr-caption") }}
    </div>
    <h2>
      <span v-if="numbered" class="kh-nr">{{ $t("kh.book.number", { n: entry.number }) }}</span>
      {{ entry.recipe.name }}
    </h2>
    <p class="kh-meta">
      <span v-if="entry.servings">{{ entry.servings }} {{ $t("kh.recipe.servings", entry.servings) }}</span>
      <span v-for="time in recipeTimes(entry.recipe, $i18n.locale)" :key="time.key">
        {{ $t(`recipe.${time.key}-time`) }}: {{ time.value }}
      </span>
    </p>
    <SafeMarkdown v-if="settings.description && entry.recipe.description" :source="entry.recipe.description" />
    <img v-if="photo" class="kh-photo" :src="recipeImage(entry.recipe.id, entry.recipe.image)" alt="">

    <div class="kh-columns">
      <div class="kh-ingredients">
        <h3>{{ $t("recipe.ingredients") }}</h3>
        <template v-for="(line, index) in entry.recipe.recipeIngredient ?? []" :key="index">
          <h4 v-if="line.title" class="kh-group">
            {{ scaleTitle(line.title, scale, $i18n.locale) }}
          </h4>
          <p class="kh-line">
            <SafeInlineHtml :html="parseIngredientText(line, scale, false)" />
          </p>
        </template>
      </div>
      <div class="kh-steps">
        <h3>{{ $t("recipe.instructions") }}</h3>
        <div v-for="(step, index) in entry.recipe.recipeInstructions ?? []" :key="index" class="kh-step">
          <h4 v-if="step.title" class="kh-group">
            {{ step.title }}
          </h4>
          <SafeMarkdown :source="khStepDisplay(index, step, entry.recipe, scale, oven).html" />
        </div>
      </div>
    </div>

    <div v-if="settings.notes && entry.recipe.notes?.length" class="kh-notes">
      <h3>{{ $t("recipe.notes") }}</h3>
      <div v-for="(note, index) in entry.recipe.notes" :key="index">
        <h4 v-if="note.title" class="kh-group">
          {{ note.title }}
        </h4>
        <SafeMarkdown :source="note.text" />
      </div>
    </div>
  </article>
</template>

<script setup lang="ts">
import { recipeTimes } from "../composables/use-kh-recipe";
import { scaleTitle } from "../lib/amounts";
import type { KhBookSettings } from "../lib/api/books";
import type { BookEntry } from "../lib/book";
import type { Oven } from "../lib/oven";
import { qrCode } from "../lib/qr";
import { khStepDisplay } from "../lib/step-text";
import { useStaticRoutes } from "~/composables/api";
import { useIngredientTextParser } from "~/composables/recipes/use-recipe-ingredients";

const props = defineProps<{
  entry: BookEntry;
  settings: KhBookSettings;
  /** The photo above the recipe (layout "top" with a photo of ours). */
  photo: boolean;
  /** "Nr. n" before the name; not on a single recipe card. */
  numbered: boolean;
  /** The oven of the printing device for the temperature brackets; null leaves them out. */
  oven: Oven | null;
  /** The address in the recipe's QR code (D115); none: no code. */
  code?: string;
}>();

const { recipeImage } = useStaticRoutes();
const { parseIngredientText } = useIngredientTextParser();

const qr = computed(() => (props.code ? qrCode(props.code) : null));

// Mealie's scale for the entry's servings: the recipe page scales its ingredients the same way
const scale = computed(() => (props.entry.recipe.recipeServings ? props.entry.servings / props.entry.recipe.recipeServings : 1));
</script>
