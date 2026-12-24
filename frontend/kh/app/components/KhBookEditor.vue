<!-- KH: the book editor (D43, designer D99): the settings on the left (above on a phone), the live preview as spreads
on the right, which stays in view while the settings scroll. In "book" mode the settings are saved by themselves; in
"recipe" mode (the recipe card) nothing is saved and only format and the recipe's options show. -->
<template>
  <div class="kh-editor">
    <div class="kh-controls d-print-none">
      <v-alert v-if="forbidden" type="info" variant="tonal" class="mb-4">
        {{ $t("kh.book.forbidden") }}
      </v-alert>
      <v-alert v-else-if="status === 'error'" type="error" variant="tonal" class="mb-4">
        {{ $t("kh.book.save-failed") }}
        <template #append>
          <v-btn variant="text" @click="retry">
            {{ $t("kh.book.retry") }}
          </v-btn>
        </template>
      </v-alert>

      <v-btn
        color="primary"
        block
        size="large"
        class="mb-1"
        :loading="pdfBusy"
        :disabled="!canPrint"
        @click="downloadPdf"
      >
        {{ $t("kh.book.pdf") }}
      </v-btn>
      <!-- v1.14: bleed and crop marks for a print shop; only for this download, so it is not stored -->
      <v-checkbox
        v-model="printShop"
        :label="$t('kh.book.print-shop')"
        :hint="$t('kh.book.print-shop-hint')"
        persistent-hint
        density="compact"
        color="primary"
        class="mb-2"
      />
      <v-btn variant="text" block class="mb-1" :disabled="!canPrint" @click="print">
        {{ $t("kh.book.print-direct") }}
      </v-btn>
      <p class="text-caption text-medium-emphasis mb-4" aria-live="polite">
        {{ $t(pdfBusy ? "kh.book.pdf-busy" : "kh.book.print-hint") }}
      </p>

      <section class="kh-section">
        <h2 class="text-subtitle-1 font-weight-bold">
          {{ $t("kh.book.format") }}
        </h2>
        <v-chip-group v-model="settings.format" mandatory column selected-class="kh-chosen">
          <v-chip v-for="format in FORMAT_KEYS" :key="format" :value="format" variant="outlined" filter>
            {{ $t(`kh.book.format-${format}`) }}
          </v-chip>
        </v-chip-group>
        <div v-if="settings.format === 'custom'" class="d-flex ga-2 mt-3">
          <v-text-field
            v-model.number="typedSize.widthMm"
            type="number"
            :min="PAGE_MM_MIN"
            :max="PAGE_MM_MAX"
            :label="$t('kh.book.width-mm')"
            :error-messages="sizeError(typedSize.widthMm)"
            density="compact"
            hide-details="auto"
          />
          <v-text-field
            v-model.number="typedSize.heightMm"
            type="number"
            :min="PAGE_MM_MIN"
            :max="PAGE_MM_MAX"
            :label="$t('kh.book.height-mm')"
            :error-messages="sizeError(typedSize.heightMm)"
            density="compact"
            hide-details="auto"
          />
        </div>
        <v-btn-toggle v-model="settings.landscape" mandatory color="primary" density="comfortable" class="mt-3">
          <v-btn :value="false">
            {{ $t("kh.book.portrait") }}
          </v-btn>
          <v-btn :value="true">
            {{ $t("kh.book.landscape") }}
          </v-btn>
        </v-btn-toggle>
      </section>

      <section class="kh-section">
        <h2 class="text-subtitle-1 font-weight-bold">
          {{ $t("kh.book.font") }}
        </h2>
        <v-chip-group v-model="settings.font" mandatory column selected-class="kh-chosen">
          <v-chip
            v-for="font in FONT_KEYS"
            :key="font"
            :value="font"
            :data-font="font"
            variant="outlined"
            filter
          >
            {{ $t(`kh.book.font-${font}`) }}
          </v-chip>
        </v-chip-group>
      </section>

      <template v-if="mode === 'book'">
        <section class="kh-section">
          <h2 class="text-subtitle-1 font-weight-bold">
            {{ $t("kh.book.layout-book") }}
          </h2>
          <v-chip-group v-model="settings.layout" mandatory column selected-class="kh-chosen">
            <v-chip v-for="layout in LAYOUT_KEYS" :key="layout" :value="layout" variant="outlined" filter>
              {{ $t(`kh.book.layout-${layout}`) }}
            </v-chip>
          </v-chip-group>
          <p class="text-caption text-medium-emphasis mt-2">
            {{ $t("kh.book.layout-hint") }}
          </p>
        </section>

        <section class="kh-section">
          <h2 class="text-subtitle-1 font-weight-bold">
            {{ $t("kh.book.cover") }}
          </h2>
          <v-switch v-model="settings.titlePage" color="primary" :label="$t('kh.book.title-page')" hide-details />
          <v-text-field v-model="settings.title" :label="$t('kh.book.title')" :maxlength="BOOK_TEXT_MAX" counter />
          <v-text-field v-model="settings.subtitle" :label="$t('kh.book.subtitle')" :maxlength="BOOK_TEXT_MAX" counter />
          <v-select v-model="settings.cover" :items="coverItems" :label="$t('kh.book.cover-image')" />
          <p class="text-caption text-medium-emphasis mb-1">
            {{ $t("kh.book.cover-own-hint") }}
          </p>
          <KhBookImageField
            v-if="cookbookId"
            :cookbook-id="cookbookId"
            name="cover"
            :has="settings.cover === 'own'"
            :version="imageVersion"
            :disabled="!canSave"
            @changed="settings.cover = $event ? 'own' : null; imageVersion++"
          />
          <v-textarea
            v-model="settings.foreword"
            :label="$t('kh.book.foreword')"
            :maxlength="FOREWORD_MAX"
            counter
            auto-grow
            rows="3"
          />
        </section>

        <section class="kh-section">
          <h2 class="text-subtitle-1 font-weight-bold">
            {{ $t("kh.book.back") }}
          </h2>
          <KhBookImageField
            v-if="cookbookId"
            :cookbook-id="cookbookId"
            name="back"
            :has="settings.backImage"
            :version="imageVersion"
            :disabled="!canSave"
            @changed="settings.backImage = $event; imageVersion++"
          />
          <v-textarea
            v-model="settings.backText"
            :label="$t('kh.book.back-text')"
            :maxlength="BACK_TEXT_MAX"
            counter
            auto-grow
            rows="2"
          />
        </section>

        <section class="kh-section">
          <h2 class="text-subtitle-1 font-weight-bold">
            {{ $t("kh.book.contents") }}
          </h2>
          <v-switch v-model="settings.toc" color="primary" :label="$t('kh.book.toc')" hide-details />
          <v-select v-model="settings.order" :items="orders" :label="$t('kh.book.order')" class="mt-2" />
        </section>
      </template>

      <section class="kh-section">
        <h2 class="text-subtitle-1 font-weight-bold">
          {{ $t("kh.book.all-recipes") }}
        </h2>
        <v-switch v-model="settings.description" color="primary" :label="$t('recipe.description')" hide-details />
        <v-switch v-model="settings.notes" color="primary" :label="$t('recipe.notes')" hide-details />
        <v-switch v-if="khOn.oven" v-model="settings.oven" color="primary" :label="$t('kh.book.oven')" hide-details />
        <v-switch v-model="settings.qr" color="primary" :label="$t('kh.book.qr')" hide-details />
        <p v-if="settings.qr" class="text-caption text-medium-emphasis">
          {{ $t(khOn.shareLinks ? "kh.book.qr-hint-open" : "kh.book.qr-hint-login") }}
          {{ $t("kh.book.qr-hint-address", { address }) }}
        </p>
        <v-alert v-if="settings.qr && codesFailed" type="error" variant="tonal" class="mt-2">
          {{ $t("kh.book.qr-failed") }}
          <template #append>
            <v-btn variant="text" @click="loadCodes">
              {{ $t("kh.book.retry") }}
            </v-btn>
          </template>
        </v-alert>
      </section>

      <section class="kh-section">
        <h2 class="text-subtitle-1 font-weight-bold">
          {{ $t(withChapters ? "kh.book.chapters" : "kh.book.recipes") }}
        </h2>
        <KhBookChapters
          v-if="withChapters && cookbookId"
          v-model:settings="settings"
          v-model:flags="flags"
          v-model:image-version="imageVersion"
          :recipes="recipes"
          :cookbook-id="cookbookId"
          :can-save="canSave"
          :can-add="canAdd"
          @add-recipe="emit('add-recipe', $event)"
        />
        <template v-else>
          <KhBookRecipeRow
            v-for="recipe in recipes"
            :key="recipe.id"
            v-model:settings="settings"
            v-model:flags="flags"
            :recipe="recipe"
            :book="mode === 'book'"
          />
        </template>
      </section>
    </div>

    <div class="kh-preview-column">
      <v-alert v-if="state.empty" type="info" variant="tonal" class="d-print-none">
        {{ $t("kh.book.empty") }}
      </v-alert>
      <template v-else>
        <p class="text-caption text-medium-emphasis mb-2 d-print-none">
          {{ $t("kh.book.zoom-hint") }}
        </p>
        <KhPrintBook ref="previewBook" v-bind="book" :spreads="spreads" preview @open="zoomed = $event" />
      </template>
    </div>

    <!-- one spread large, with paging; never printed (the print is the book in the preview column) -->
    <v-dialog :model-value="zoomed !== null" fullscreen class="d-print-none" @update:model-value="zoomed = null">
      <v-card v-if="zoomed !== null">
        <v-toolbar density="compact" color="surface">
          <v-btn :icon="$globals.icons.chevronLeft" :disabled="zoomed === 0" :aria-label="$t('kh.book.zoom-prev')" @click="page(-1)" />
          <v-toolbar-title class="text-body-1">
            {{ $t("kh.book.zoom-title", { n: zoomed + 1, total: spreads.length }) }}
          </v-toolbar-title>
          <v-btn
            :icon="$globals.icons.chevronRight"
            :disabled="zoomed === spreads.length - 1"
            :aria-label="$t('kh.book.zoom-next')"
            @click="page(1)"
          />
          <v-btn :icon="$globals.icons.close" :aria-label="$t('general.close')" @click="zoomed = null" />
        </v-toolbar>
        <div class="kh-zoom">
          <KhPrintBook v-bind="book" :spreads="[spreads[zoomed]!]" preview />
        </div>
      </v-card>
    </v-dialog>
  </div>
</template>

<script setup lang="ts">
import { onKeyStroke } from "@vueuse/core";
import { computed } from "vue";
import KhBookChapters from "./KhBookChapters.vue";
import KhBookImageField from "./KhBookImageField.vue";
import KhBookRecipeRow from "./KhBookRecipeRow.vue";
import KhPrintBook from "./KhPrintBook.vue";
import { useBookSaving } from "../composables/use-kh-book";
import type { KhBookFont, KhBookSettings, KhRecipeFlags } from "../lib/api/books";
import { KhBooksApi, printCodeUrl } from "../lib/api/books";
import { editorState } from "../lib/book";
import { bookDocument, pdfFileName, saveFile } from "../lib/book-pdf";
import { bookSpreads, chapterViews } from "../lib/book-pages";
import { useKhOn } from "../composables/use-kh-addons";
import { useKhOven } from "../lib/oven";
import { welcomeAddress } from "../lib/setup-wizard";
import { useRequests } from "~/composables/api/api-client";
import { alert } from "~/composables/use-toast";
import type { RecipeOut } from "~/lib/api/types/recipe";

// as the server takes them
const BOOK_TEXT_MAX = 120;
const FOREWORD_MAX = 2000;
const BACK_TEXT_MAX = 600;
const PAGE_MM_MIN = 80;
const PAGE_MM_MAX = 420;
const FORMAT_KEYS = ["a4", "a5", "square", "custom"] as const;
const LAYOUT_KEYS = ["spread", "top", "text"] as const;
const FONT_KEYS: KhBookFont[] = ["roboto", "lora", "nunito", "kalam"];

const props = defineProps<{
  mode: "book" | "recipe";
  recipes: RecipeOut[];
  /** Whether this user may change the cookbook's settings (the cookbook of their own household). */
  canSave: boolean;
  /** The cookbook's id for saving and its pictures; "book" mode only. */
  cookbookId?: string;
  /** Recipes can be added to the book (a one-category cookbook of the own household). */
  canAdd?: boolean;
}>();
const settings = defineModel<KhBookSettings>("settings", { required: true });
const flags = defineModel<Record<string, KhRecipeFlags>>("flags", { required: true });
const emit = defineEmits<{ "add-recipe": [{ slug: string; chapterId: string }] }>();

const i18n = useI18n();
const { $globals, $khFeatures } = useNuxtApp();
const books = new KhBooksApi(useRequests());
const oven = useKhOven();
const khOn = useKhOn();
const imageVersion = ref(Date.now()); // a picture shown fresh after each upload

const { status, retry } = useBookSaving(props.cookbookId ?? "", settings, props.mode === "book" && props.canSave);
const forbidden = computed(() => props.mode === "book" && (!props.canSave || status.value === "forbidden"));

const orders = computed(() => [
  { title: i18n.t("kh.book.order-category"), value: "category" },
  { title: i18n.t("kh.book.order-alpha"), value: "alpha" },
]);
const withChapters = computed(() => props.mode === "book" && settings.value.order === "category");
const state = computed(() => editorState(props.recipes, settings.value, flags.value));
// a recipe card is one recipe without chapter, cover or contents
const pageSettings = computed(() => (props.mode === "book" ? settings.value : { ...settings.value, order: "alpha" as const, titlePage: false, toc: false }));
const chapters = computed(() => chapterViews(props.recipes, state.value.entries, pageSettings.value, i18n.t("kh.book.chapter-other")));
const spreads = computed(() => bookSpreads(pageSettings.value, chapters.value));
// what the preview and the large view share
const book = computed(() => ({
  settings: settings.value,
  chapters: chapters.value,
  cookbookId: props.cookbookId ?? null,
  imageVersion: imageVersion.value,
  coverRecipe: coverRecipe.value,
  numbered: props.mode === "book" && state.value.entries.length > 1,
  oven: settings.value.oven && khOn.value.oven ? oven.value : null,
  codes: settings.value.qr ? codes.value : {},
}));

// The recipes' QR codes (D115): each holds a link from the server, asked for once the switch is on. Nothing prints
// before they are there, or a book would come out without them. A recipe that was deleted gets none.
const address = welcomeAddress($khFeatures.baseUrl, window.location.origin);
const codes = ref<Record<string, string>>({}); // by recipe slug
const codesBusy = ref(false);
const codesFailed = ref(false);
const canPrint = computed(() => !state.value.empty && !!state.value.entries.length && !(settings.value.qr && (codesBusy.value || codesFailed.value)));
const printedSlugs = computed(() => state.value.entries.map(entry => entry.recipe.slug ?? ""));
/** Asks for the links that are missing, one request at a time so that no recipe gets two. */
async function loadCodes() {
  if (codesBusy.value) return;
  codesFailed.value = false; // also when the recipe that failed is out of the book by now
  const missing = printedSlugs.value.filter(slug => !codes.value[slug]);
  if (!settings.value.qr || !missing.length) return;
  codesBusy.value = true;
  const { data } = await books.printLinks(missing);
  codesBusy.value = false;
  codesFailed.value = !data;
  for (const [slug, token] of Object.entries(data ?? {})) codes.value[slug] = printCodeUrl(address, token);
  // recipes that came into the book meanwhile
  if (data && printedSlugs.value.some(slug => !codes.value[slug] && !missing.includes(slug))) await loadCodes();
}
watch(() => [settings.value.qr, printedSlugs.value.join()].join(), loadCodes, { immediate: true });

// The own page size as typed: only a size the server takes goes into the settings, so a wrong one never keeps the
// other changes from being saved.
const typedSize = reactive<{ widthMm: number | ""; heightMm: number | "" }>({ widthMm: settings.value.widthMm, heightMm: settings.value.heightMm });
const sizeError = (mm: number | "") =>
  (mm !== "" && mm >= PAGE_MM_MIN && mm <= PAGE_MM_MAX ? "" : i18n.t("kh.book.size-error", { min: PAGE_MM_MIN, max: PAGE_MM_MAX }));
watch(typedSize, ({ widthMm, heightMm }) => {
  if (widthMm !== "" && !sizeError(widthMm)) settings.value.widthMm = widthMm;
  if (heightMm !== "" && !sizeError(heightMm)) settings.value.heightMm = heightMm;
});

// the spread shown large (its index), null while none is
const zoomed = ref<number | null>(null);
function page(step: number) {
  if (zoomed.value === null) return;
  zoomed.value = Math.min(spreads.value.length - 1, Math.max(0, zoomed.value + step));
}
onKeyStroke("ArrowLeft", () => page(-1));
onKeyStroke("ArrowRight", () => page(1));

// the cover picture: an own one, or the photo of a recipe marked "photo is ours"
const ownPhotos = computed(() => props.recipes.filter(recipe => recipe.image && flags.value[recipe.slug ?? ""]?.ownPhoto));
const coverItems = computed(() => [
  { title: i18n.t("kh.book.cover-none"), value: null },
  ...(settings.value.cover === "own" ? [{ title: i18n.t("kh.book.cover-own"), value: "own" }] : []),
  ...ownPhotos.value.map(recipe => ({ title: i18n.t("kh.book.cover-recipe", { name: recipe.name ?? "" }), value: recipe.slug ?? "" })),
]);
const coverRecipe = computed(() => ownPhotos.value.find(recipe => recipe.slug === settings.value.cover) ?? null);

function print() {
  window.print();
}

// the PDF from the server (D100): the preview's pages at the real size, the same on every device
const previewBook = ref<{ $el: Node } | null>(null);
const pdfBusy = ref(false);
const printShop = ref(false);
async function downloadPdf() {
  const root = previewBook.value?.$el;
  if (!(root instanceof Element)) return;
  pdfBusy.value = true;
  const { data, error } = await books.pdf(bookDocument(root, settings.value, i18n.locale.value, printShop.value));
  pdfBusy.value = false;
  if (error || !data) alert.error(i18n.t("kh.book.pdf-failed"));
  else saveFile(data, pdfFileName(settings.value.title, i18n.t("kh.book.pdf-name")));
}
</script>

<style scoped>
.kh-editor {
  display: grid;
  gap: 24px;
}

.kh-section {
  margin-bottom: 20px;
}

.kh-chosen {
  background: rgb(var(--v-theme-primary));
  color: rgb(var(--v-theme-on-primary));
}

/* iPad upright and laptops: settings and preview side by side, the preview stays in view while the settings scroll */
@media (min-width: 741px) {
  .kh-editor {
    grid-template-columns: 280px minmax(0, 1fr);
    align-items: start;
  }
  .kh-preview-column {
    position: sticky;
    top: 72px;
    max-height: calc(100vh - 88px);
    overflow-y: auto;
  }
}

@media (min-width: 1100px) {
  .kh-editor {
    grid-template-columns: 360px minmax(0, 1fr);
  }
}

@media print {
  .kh-editor {
    display: block;
  }
  .kh-preview-column {
    position: static;
    max-height: none;
    overflow: visible;
  }
}
</style>
