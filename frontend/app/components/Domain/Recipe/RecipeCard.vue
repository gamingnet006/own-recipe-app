<template>
  <!-- Wrap v-hover with a div to provide a proper DOM element for the transition -->
  <!-- KH: with every tag and the whole name the cards of a row differ, so each one fills the height of its row -->
  <div class="h-100">
    <v-hover
      v-slot="{ isHovering, props: hoverProps }"
      :open-delay="50"
    >
      <v-card
        v-bind="hoverProps"
        class="h-100 d-flex flex-column"
        :class="{ 'on-hover': isHovering }"
        :style="{ cursor }"
        :elevation="isHovering ? 12 : 2"
        :to="recipeRoute"
        :min-height="imageHeight + 75"
        @click.self="$emit('click')"
      >
        <RecipeCardImage
          small
          class="flex-grow-0"
          :icon-size="imageHeight"
          :height="imageHeight"
          :slug="slug"
          :recipe-id="recipeId"
          :image-version="image"
        >
          <v-expand-transition v-if="description">
            <div
              v-if="isHovering"
              class="d-flex transition-fast-in-fast-out bg-secondary v-card--reveal"
              style="height: 100%"
            >
              <v-card-text class="v-card--text-show white--text">
                <div class="descriptionWrapper">
                  <SafeMarkdown :source="description" />
                </div>
              </v-card-text>
            </div>
          </v-expand-transition>
        </RecipeCardImage>
        <!-- KH: the whole name (text-wrap) and who added the recipe -->
        <v-card-title class="px-4 text-wrap" style="font-size: 1.25rem;">
          {{ name }}
          <KhAddedBy v-if="isOwnGroup" :recipe-id="recipeId" class="text-body-large" />
        </v-card-title>

        <div class="recipe-card-footer">
          <!-- KH: every tag, not only the first two -->
          <RecipeChips
            v-if="tags.length > 0"
            class="recipe-card-tags px-4"
            :truncate="false"
            :items="tags"
            :title="false"
            small
            url-prefix="tags"
            @item-selected="(item, urlPrefix) => $emit('itemSelected', item, urlPrefix)"
          />

          <slot name="actions">
            <v-card-actions
              v-if="showRecipeContent"
              class="recipe-card-actions px-1 py-0"
            >
              <RecipeFavoriteBadge
                v-if="isOwnGroup"
                :recipe-id="recipeId"
                show-always
              />
              <div v-else class="px-1" /> <!-- Empty div to keep the layout consistent -->

              <!-- KH: no stars, Kochheft does not use ratings (D38) -->
              <v-spacer />
              <!-- KH: warning sign for intolerances in the household (D44) -->
              <KhAllergenMark v-if="isOwnGroup && khOn.allergens" :slug="slug" />
              <!-- If we're not logged-in, no items display, so we hide this menu -->
              <RecipeContextMenu
                v-if="isOwnGroup && showRecipeContent"
                color="grey-darken-2"
                :slug="slug"
                :menu-icon="$globals.icons.dotsVertical"
                :name="name"
                :recipe-id="recipeId"
                :use-items="{
                  delete: false,
                  edit: false,
                  download: true,
                  downloadPdf: true,
                  mealplanner: true,
                  shoppingList: true,
                  print: false,
                  printPreferences: false,
                  share: true,
                }"
                @deleted="$emit('delete', slug)"
              />
            </v-card-actions>
          </slot>
        </div>
        <slot />
      </v-card>
    </v-hover>
  </div>
</template>

<script setup lang="ts">
import RecipeFavoriteBadge from "./RecipeFavoriteBadge.vue";
import RecipeChips, { type UrlPrefixParam } from "./RecipeChips.vue";
import RecipeContextMenu from "./RecipeContextMenu/RecipeContextMenu.vue";
import RecipeCardImage from "./RecipeCardImage.vue";
import { useLoggedInState } from "~/composables/use-logged-in-state";
import { useKhOn } from "~~/kh/app/composables/use-kh-addons"; // KH: add-on switches (D46)
import type { TagOut } from "~/lib/api/types/recipe";

interface Props {
  name: string;
  slug: string;
  description?: string | null;
  rating?: number;
  ratingColor?: string;
  image?: string;
  tags?: Array<any>;
  recipeId: string;
  imageHeight?: number;
}
const props = withDefaults(defineProps<Props>(), {
  description: null,
  rating: 0,
  ratingColor: "secondary",
  image: undefined,
  tags: () => [],
  imageHeight: 200,
});

defineEmits<{
  click: [];
  delete: [slug: string];
  itemSelected: [item: TagOut, urlPrefix: UrlPrefixParam];
}>();

const auth = useMealieAuth();
const { isOwnGroup } = useLoggedInState();
const khOn = useKhOn(); // KH: D46

const route = useRoute();
const groupSlug = computed(() => route.params.groupSlug || auth.user.value?.groupSlug || "");
const showRecipeContent = computed(() => props.recipeId && props.slug);
const recipeRoute = computed<string>(() => {
  return showRecipeContent.value ? `/g/${groupSlug.value}/r/${props.slug}` : "";
});
const cursor = computed(() => showRecipeContent.value ? "pointer" : "auto");
</script>

<style>
.v-card--reveal {
  align-items: center;
  bottom: 0;
  justify-content: center;
  opacity: 0.8;
  position: absolute;
  width: 100%;
}
.v-card--text-show {
  opacity: 1 !important;
}
.headerClass {
  white-space: nowrap;
  word-break: normal;
  overflow: hidden;
  text-overflow: ellipsis;
}
.descriptionWrapper {
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 8;
  line-clamp: 8;
  overflow: hidden;
  overflow-wrap: anywhere;
}
.recipe-card-footer {
  flex-grow: 1;
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  min-height: 84px;
}
.recipe-card-tags {
  display: flex;
  flex-wrap: wrap; /* KH: every tag shows */
  gap: 4px;
  min-width: 0;
  overflow: hidden;
}
.recipe-card-tags .v-chip {
  flex: 0 1 auto;
  margin: 0 !important;
}
.recipe-card-tags .v-chip__content {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.recipe-card-actions {
  width: 100%;
}
</style>
