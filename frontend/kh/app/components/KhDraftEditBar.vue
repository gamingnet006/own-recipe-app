<!-- KH: under the recipe editor opened with "Save and edit" from a draft (?khDraft): back to the review (leaves without
saving, so the recipe becomes the draft again; the page asks first when something was edited) or save and finish. -->
<template>
  <div v-if="fromDraft" class="d-flex flex-wrap justify-end ga-2 mt-6 mb-4">
    <v-btn variant="outlined" :prepend-icon="$globals.icons.arrowLeftBold" @click="emit('back')">
      {{ t("kh.drafts.edit-bar.back") }}
    </v-btn>
    <v-btn color="success" :prepend-icon="$globals.icons.save" @click="emit('save')">
      {{ t("kh.drafts.edit-bar.save") }}
    </v-btn>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { draftFlag } from "../lib/draft-edit";

const emit = defineEmits<{ back: []; save: [] }>();
const { t } = useI18n();
const route = useRoute();
const fromDraft = computed(() => !!draftFlag(route.query));
</script>
