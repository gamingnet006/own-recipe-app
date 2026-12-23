<!-- KH: the book's pages (D43, designer D99): on screen the spreads side by side at the chosen page size, in print
the same pages one after the other at that size. What the preview shows is what the print dialog prints. -->
<template>
  <div v-if="chapters.some(chapter => chapter.entries.length)" class="kh-print" :class="{ 'kh-preview': preview }" :style="pageVars" :data-font="settings.font">
    <div
      v-for="(spread, s) in spreads"
      :key="s"
      class="kh-spread"
      v-bind="zoomable ? { 'role': 'button', 'tabindex': 0, 'aria-label': $t('kh.book.zoom-open', { n: s + 1 }) } : {}"
      @click="zoomable && onOpen!(s)"
      @keydown.enter="zoomable && onOpen!(s)"
    >
      <template v-for="side in SIDES" :key="side">
        <div v-if="!spread[side]" class="kh-sheet kh-none" aria-hidden="true" />
        <section v-else class="kh-sheet" :class="[`kh-${side}`, `kh-page-${spread[side]!.kind}`, { 'kh-first': s === firstSpread && side === firstSide }]">
          <template v-if="spread[side]!.kind === 'cover'">
            <img v-if="coverSrc" class="kh-cover-image" :src="coverSrc" alt="">
            <div class="kh-cover-titles">
              <h1>{{ settings.title }}</h1>
              <p v-if="settings.subtitle">
                {{ settings.subtitle }}
              </p>
            </div>
          </template>

          <template v-else-if="spread[side]!.kind === 'foreword'">
            <h2>{{ $t("kh.book.foreword") }}</h2>
            <p v-for="(paragraph, p) in paragraphs(settings.foreword)" :key="p">
              {{ paragraph }}
            </p>
          </template>

          <template v-else-if="spread[side]!.kind === 'toc'">
            <h2>{{ $t("kh.book.toc") }}</h2>
            <template v-for="chapter in chapters" :key="chapter.id">
              <h4 v-if="chapter.name && chapter.entries.length" class="kh-toc-chapter">
                {{ chapter.name }}
              </h4>
              <ol>
                <li v-for="entry in chapter.entries" :key="entry.recipe.id">
                  {{ $t("kh.book.number", { n: entry.number }) }} {{ entry.recipe.name }}
                </li>
              </ol>
            </template>
          </template>

          <template v-else-if="spread[side]!.kind === 'chapter-image'">
            <img class="kh-full-image" :src="imageUrl(`chapter-${chapterOf(spread[side]!).id}`)" alt="">
          </template>

          <template v-else-if="spread[side]!.kind === 'chapter'">
            <p class="kh-eyebrow">
              {{ $t("kh.book.chapter-n", { n: chapterIndex(spread[side]!) + 1 }) }}
            </p>
            <h1>{{ chapterOf(spread[side]!).name }}</h1>
            <ol class="kh-chapter-list">
              <li v-for="entry in chapterOf(spread[side]!).entries" :key="entry.recipe.id">
                {{ entry.recipe.name }}
              </li>
            </ol>
          </template>

          <template v-else-if="spread[side]!.kind === 'photo'">
            <img class="kh-full-image" :src="recipeImage(entryOf(spread[side]!).recipe.id, entryOf(spread[side]!).recipe.image)" alt="">
            <p class="kh-caption">
              {{ entryOf(spread[side]!).recipe.name }}
            </p>
          </template>

          <KhPrintRecipe
            v-else-if="spread[side]!.kind === 'recipe'"
            :entry="entryOf(spread[side]!)"
            :settings="settings"
            :photo="photoOf(spread[side]!)"
            :numbered="numbered"
            :oven="oven"
            :code="codes[entryOf(spread[side]!).recipe.slug ?? '']"
          />

          <template v-else-if="spread[side]!.kind === 'back'">
            <img v-if="settings.backImage" class="kh-back-image" :src="imageUrl('back')" alt="">
            <div class="kh-back-text">
              <p v-for="(paragraph, p) in paragraphs(settings.backText)" :key="p">
                {{ paragraph }}
              </p>
            </div>
          </template>
        </section>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import KhPrintRecipe from "./KhPrintRecipe.vue";
import { bookImageUrl, type KhBookImageName, type KhBookSettings } from "../lib/api/books";
import type { BookEntry } from "../lib/book";
import { pageRule, pageSize, type BookChapterView, type BookPage, type BookSpread } from "../lib/book-pages";
import type { Oven } from "../lib/oven";
import { useStaticRoutes } from "~/composables/api";
import type { RecipeOut } from "~/lib/api/types/recipe";

const SIDES = ["left", "right"] as const;
const A4_WIDTH = 210; // the type was set for A4; other formats scale it, within limits
const SCALE_MIN = 0.8;
const SCALE_MAX = 1.15;

const props = defineProps<{
  settings: KhBookSettings;
  spreads: BookSpread[];
  chapters: BookChapterView[];
  /** The cookbook whose own pictures are shown; null for a recipe card. */
  cookbookId: string | null;
  /** Changes after an upload, so the browser loads the picture anew. */
  imageVersion: number;
  /** The recipe whose photo is the cover, if any. */
  coverRecipe: RecipeOut | null;
  /** "Nr. n" before each recipe; not on a single recipe card. */
  numbered: boolean;
  /** The oven of the printing device for the temperature brackets; null leaves them out. */
  oven: Oven | null;
  /** The addresses in the recipes' QR codes by slug (D115); a recipe without one has no code. */
  codes: Record<string, string>;
  /** On screen as spreads instead of the printout. */
  preview: boolean;
  /** A tapped spread (its index) to show large; declared as a prop so the spreads are buttons only with a listener. */
  onOpen?: (spread: number) => void;
}>();

const { recipeImage } = useStaticRoutes();
const zoomable = computed(() => props.preview && !!props.onOpen);

const size = computed(() => pageSize(props.settings));
const pageVars = computed(() => ({
  "--pw": String(size.value.width),
  "--ph": String(size.value.height),
  "--scale": String(Math.min(SCALE_MAX, Math.max(SCALE_MIN, Math.min(size.value.width, size.value.height * 0.75) / A4_WIDTH))),
}));

// the print dialog takes the page size from @page, which cannot read CSS variables: one <style> while the book shows
let pageStyle: HTMLStyleElement | null = null;
watchEffect(() => {
  pageStyle ??= document.head.appendChild(document.createElement("style"));
  pageStyle.textContent = pageRule(props.settings);
});
onBeforeUnmount(() => pageStyle?.remove());

// the first printed page starts the print without a page break before it
const firstSpread = computed(() => props.spreads.findIndex(spread => spread.left || spread.right));
const firstSide = computed(() => (props.spreads[firstSpread.value]?.left ? "left" : "right"));

const imageUrl = (name: KhBookImageName) => (props.cookbookId ? bookImageUrl(props.cookbookId, name, props.imageVersion) : "");
const coverSrc = computed(() => {
  if (props.settings.cover === "own") return imageUrl("cover");
  return props.coverRecipe ? recipeImage(props.coverRecipe.id, props.coverRecipe.image) : "";
});

/** A text's paragraphs: each line on its own, empty lines left out. */
const paragraphs = (text: string) => text.split(/\n+/).map(line => line.trim()).filter(Boolean);
const chapterOf = (page: BookPage) => (page as { chapter: BookChapterView }).chapter;
const chapterIndex = (page: BookPage) => (page as { index: number }).index;
const entryOf = (page: BookPage) => (page as { entry: BookEntry }).entry;
const photoOf = (page: BookPage) => !!(page as { photo?: boolean }).photo;
</script>
