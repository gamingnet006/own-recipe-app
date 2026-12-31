<template>
  <div>
    <!-- Edit Dialog -->
    <BaseDialog
      v-if="editTarget"
      v-model="dialogStates.edit"
      width="100%"
      max-width="1100px"
      :icon="$globals.icons.pages"
      :title="$t('general.edit')"
      :submit-icon="$globals.icons.save"
      :submit-text="$t('general.save')"
      :submit-disabled="!editTarget.queryFilterString"
      can-submit
      disable-submit-on-enter
      @submit="editCookbook"
    >
      <v-card-text>
        <CookbookEditor
          v-model="editTarget"
        />
      </v-card-text>
    </BaseDialog>

    <!-- KH: delete from the collection's page -->
    <BaseDialog
      v-model="dialogStates.delete"
      bottom-sheet
      :title="$t('general.delete-with-name', { name: $t('kh.collections.one') })"
      :icon="$globals.icons.alertCircle"
      color="error"
      can-confirm
      @confirm="deleteCookbook"
    >
      <v-card-text>
        <p>{{ $t("general.confirm-delete-generic-with-name", { name: $t("kh.collections.one") }) }}</p>
        <p v-if="book" class="mt-4 ml-4">
          {{ book.name }}
        </p>
      </v-card-text>
    </BaseDialog>

    <v-container
      v-if="book"
      class="my-0"
    >
      <v-sheet
        color="transparent"
        class="d-flex flex-column w-100 pa-0 ma-0"
        elevation="0"
      >
        <div class="d-flex align-center w-100 mb-2">
          <v-toolbar-title class="headline mb-0">
            <v-icon size="large" class="mr-3">
              {{ $globals.icons.pages }}
            </v-icon>
            {{ book.name }}
          </v-toolbar-title>
          <!-- KH: one ⋮ menu (PDF, edit, delete) instead of the button row -->
          <BaseMenu
            v-if="headerButtons.length"
            class="flex-shrink-0"
            :activator="{ icon: $globals.icons.dotsVertical, text: '', event: 'menu' }"
            :children="headerButtons"
            @menu="onMenu"
          />
          <!-- KH: the family cookbook's editor (D43) -->
          <v-btn
            v-if="isOwnGroup && khOn.books"
            variant="text"
            :prepend-icon="$globals.icons.printer"
            :to="`/g/${route.params.groupSlug}/kochbuch/${slug}`"
          >
            {{ $t("kh.book.print-as-book") }}
          </v-btn>
        </div>
        <SafeMarkdown v-if="book.description" :source="book.description" class="subtitle-1 text-grey-lighten-1 mb-2" />
      </v-sheet>

      <v-container class="pa-0">
        <!-- KH: a tag on a card leads to all recipes with it, before it did nothing here -->
        <RecipeCardSection
          class="mb-5 mx-1"
          :recipes="recipes"
          :query="{ cookbook: slug }"
          @sort-recipes="assignSorted"
          @replace-recipes="replaceRecipes"
          @append-recipes="appendRecipes"
          @delete="removeRecipe"
          @item-selected="(item, type) => router.push(`/g/${groupSlug}?${type}=${item.id}`)"
        />
      </v-container>
    </v-container>
  </div>
</template>

<script setup lang="ts">
import { useLazyRecipes } from "~/composables/recipes";
import RecipeCardSection from "@/components/Domain/Recipe/RecipeCardSection.vue";
import { useCookbookStore } from "~/composables/store/use-cookbook-store";
import { useCookbook } from "~/composables/use-group-cookbooks";
import { useLoggedInState } from "~/composables/use-logged-in-state";
import type { CookBookOut } from "~/lib/api/types/cookbook";
import CookbookEditor from "~/components/Domain/Cookbook/CookbookEditor.vue";
import { collectionMenu } from "~~/kh/app/lib/collections"; // KH
import { useKhOn } from "~~/kh/app/composables/use-kh-addons"; // KH: add-on switches (D46)
import type { ButtonOption } from "~/components/global/BaseMenu.vue";
import { useDownloader } from "~/composables/api/use-downloader";
import { loader } from "~/composables/use-toast";
import { useUserApi } from "~/composables/api";

const auth = useMealieAuth();
const { isOwnGroup } = useLoggedInState();

const route = useRoute();
const khOn = useKhOn(); // KH: D46
const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");

const { recipes, appendRecipes, assignSorted, removeRecipe, replaceRecipes } = useLazyRecipes(isOwnGroup.value ? null : groupSlug.value);
const slug = route.params.slug as string;
const { getOne } = useCookbook(isOwnGroup.value ? null : groupSlug.value);
const { actions } = useCookbookStore();
const router = useRouter();

const book = getOne(slug);

const isOwnHousehold = computed(() => {
  if (!(auth.user.value && book.value?.householdId)) {
    return false;
  }

  return auth.user.value.householdId === book.value.householdId;
});
const canEdit = computed(() => isOwnGroup.value && isOwnHousehold.value && !!auth.user.value?.canOrganize); // KH: organizers only

const api = useUserApi();
const download = useDownloader();
const i18n = useI18n();
const { $globals } = useNuxtApp();

const downloadingPdf = ref(false);

const headerButtons = computed<ButtonOption[]>(() => [
  ...(isOwnGroup.value
    ? [{
        icon: $globals.icons.download,
        // KH: Kochheft's own texts, Mealie's German has the English ones
        text: downloadingPdf.value ? i18n.t("kh.collections.preparing-pdf") : i18n.t("kh.collections.download-pdf"),
        event: "download-pdf",
        loading: downloadingPdf.value,
      }]
    : []),
  // KH: edit and delete only for people who organize (collectionMenu)
  ...collectionMenu("page", canEdit.value).map(entry => ({
    icon: $globals.icons[entry.icon as keyof typeof $globals.icons],
    text: i18n.t(entry.text),
    event: entry.event,
  })),
]);

function onMenu(event: string) {
  if (event === "download-pdf") downloadPdf();
  else if (event === "edit") handleEditCookbook();
  else if (event === "delete") dialogStates.delete = true;
}

async function downloadPdf() {
  if (!book.value || downloadingPdf.value) {
    return;
  }
  downloadingPdf.value = true;
  // A big cookbook takes a while to render, and the browser shows nothing until the file arrives.
  loader.info(i18n.t("recipe.preparing-pdf"));
  try {
    await download(api.cookbooks.getPdfUrl(book.value.id), `${book.value.slug}.pdf`);
  }
  finally {
    downloadingPdf.value = false;
    loader.close();
  }
}

const dialogStates = reactive({
  edit: false,
  delete: false,
});

const editTarget = ref<CookBookOut | null>(null);
function handleEditCookbook() {
  dialogStates.edit = true;
  editTarget.value = book.value;
}

/** KH: deletes this collection and goes back to the list. */
async function deleteCookbook() {
  if (!book.value) {
    return;
  }
  await actions.deleteOne(book.value.id);
  dialogStates.delete = false;
  router.push(`/g/${route.params.groupSlug}/sammlungen`);
}

async function editCookbook() {
  if (!editTarget.value) {
    return;
  }
  const response = await actions.updateOne(editTarget.value);

  if (response?.slug && book.value?.slug !== response?.slug) {
    // if name changed, redirect to new slug
    router.push(`/g/${route.params.groupSlug}/cookbooks/${response?.slug}`);
  }
  else {
    // otherwise reload the page, since the recipe criteria changed
    router.go(0);
  }
  dialogStates.edit = false;
  editTarget.value = null;
}

useSeoMeta({
  // KH: follows the collection once it has loaded; the name of one, not Mealie's English "Cookbook", before that
  title: () => book?.value?.name || i18n.t("kh.collections.one"),
});
</script>
