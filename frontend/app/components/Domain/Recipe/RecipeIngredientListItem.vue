<template>
  <div class="text-subtitle-1 dense-markdown ingredient-item" :class="{ 'kh-columns': columns }">
    <!-- KH: amount and unit in a cell of their own, so the recipe page can set them in two columns -->
    <span class="kh-amount">
      <SafeMarkdown
        v-if="parsedIng.quantity"
        class="d-inline"
        :source="parsedIng.quantity"
      />
      <template v-if="parsedIng.unit">
        {{ parsedIng.unit }}
      </template>
    </span>
    <span class="kh-what">
      <template v-if="parsedIng.note && !parsedIng.name">
        <SafeMarkdown class="text-bold d-inline" :source="parsedIng.note" />
        <RecipeIngredientSubstitutions v-if="showSubstitutions" :ingredient="ingredient" :scale="scale" />
      </template>
      <template v-else-if="parsedIng.recipeLink">
        <SafeMarkdown class="text-bold d-inline" :source="parsedIng.recipeLink" />
        <RecipeIngredientSubstitutions v-if="showSubstitutions" :ingredient="ingredient" :scale="scale" />
        <SafeMarkdown v-if="parsedIng.note" class="note" :source="parsedIng.note" />
      </template>
      <template v-else>
        <SafeMarkdown
          v-if="parsedIng.name"
          class="text-bold d-inline"
          :source="parsedIng.name"
        />
        <!-- sits before the note, which takes a full block row beneath -->
        <RecipeIngredientSubstitutions v-if="showSubstitutions" :ingredient="ingredient" :scale="scale" />
        <SafeMarkdown
          v-if="parsedIng.note"
          class="note"
          :source="parsedIng.note"
        />
      </template>
    </span>
  </div>
</template>

<script setup lang="ts">
import type { RecipeIngredient } from "~/lib/api/types/household";
import { useIngredientTextParser } from "~/composables/recipes";
import RecipeIngredientSubstitutions from "~/components/Domain/Recipe/RecipeIngredientSubstitutions.vue";
import { useKhShared } from "~~/kh/app/composables/use-kh-shared"; // KH: explicit, vitest has no Nuxt auto-imports

interface Props {
  ingredient: RecipeIngredient;
  scale?: number;
  // off by default: the shopping list and the add-to-list dialog reuse this row, and a menu
  // button is noise in both. the recipe renderer opts in
  showSubstitutions?: boolean;
  columns?: boolean; // KH: amount and unit left, food and note right
}
const props = withDefaults(defineProps<Props>(), {
  scale: 1,
  showSubstitutions: false,
  columns: false,
});
const route = useRoute();
const auth = useMealieAuth();
const { visitor } = useKhShared();
// KH: without a group no link: a visitor with a share link reads a linked recipe's name, its page asks for the login (D115)
const groupSlug = computed(() => visitor.value ? "" : route.params.groupSlug || auth.user?.value?.groupSlug || "");
const { useParsedIngredientText } = useIngredientTextParser();

const parsedIng = computed(() => {
  return useParsedIngredientText(props.ingredient, props.scale, true, groupSlug.value.toString());
});
</script>

<style lang="scss">
// Ensure continuous inline flow to prevent orphan quantities on line wrap
.ingredient-item {
  display: block;
  line-height: 1.5;
  word-break: normal;

  .d-inline {
    display: inline;
    & > p {
      display: inline;
      &:has(> sub) > sup {
        letter-spacing: -0.05rem;
      }
    }
    sup {
      & + span {
        letter-spacing: -0.05rem;
      }
      &:before {
        letter-spacing: 0rem;
      }
    }

    &:not(.text-bold):not(.note)::after {
      content: " ";
    }
  }

  .text-bold {
    display: inline;
    font-weight: bold;
    white-space: normal;
    word-break: break-word;

    &::before {
      content: " ";
    }
    & > p {
      display: inline;
    }
  }

  // vuetify sizes an icon button for a toolbar, far taller than the line of text this one
  // sits on; left alone it sets the row's height and pushes the note down. sized to the line
  // instead, so the box, the icon glyph and the line are all the same height -- the glyph
  // follows font-size, not the box, so it renders unchanged
  .v-btn--icon {
    margin-inline-start: 0.25em;
    line-height: inherit;
    width: 1lh;
    height: 1lh;

    // the tap target stays finger-sized as a transparent halo over the rows either side,
    // rather than a taller box that would push them apart
    &::before {
      content: "";
      position: absolute;
      inset: -0.75rem;
    }
  }
}

// KH: the two cells flow inline like before, unless the recipe page asks for columns
.ingredient-item .kh-amount,
.ingredient-item .kh-what {
  display: contents;
}

// KH: one fixed column width for every line, so the amounts line up on the right and every food starts at the same
// place, also on lines without an amount
.ingredient-item.kh-columns {
  display: grid;
  grid-template-columns: 6.5rem minmax(0, 1fr);
  column-gap: 1rem;

  .kh-amount,
  .kh-what {
    display: block;
  }

  .kh-amount {
    text-align: right;
    white-space: nowrap;
  }

  .text-bold::before {
    content: none;
  }
}

.note {
  width: 100%;
  display: block;
  margin-top: 2px;
  line-height: 1.35em;
  font-size: 0.85em;
  opacity: 0.7;
  white-space: normal;
  word-break: break-word;
}
</style>
