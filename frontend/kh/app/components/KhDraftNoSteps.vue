<!-- KH: the banner at the top of a draft whose recognition found no steps: look at the video yourself, or add the steps
(the page saves the draft and opens the recipe editor at its steps). -->
<template>
  <v-alert
    v-if="show"
    type="warning"
    variant="tonal"
    prominent
    class="mb-4"
    :title="t('kh.drafts.no-steps-banner.title')"
  >
    <p>{{ t("kh.drafts.no-steps-banner.body") }}</p>
    <div class="d-flex flex-wrap ga-2 mt-3">
      <v-btn v-if="href" variant="outlined" :href="href" target="_blank" rel="noopener noreferrer">
        {{ t("kh.drafts.no-steps-banner.video") }}
      </v-btn>
      <v-btn variant="outlined" @click="emit('add')">
        {{ t("kh.drafts.no-steps-banner.add") }}
      </v-btn>
    </div>
  </v-alert>
</template>

<script setup lang="ts">
import { useI18n } from "vue-i18n";
import type { KhDraftWarning } from "../lib/api/drafts";
import { sourceHref } from "../lib/draft-edit";

const props = defineProps<{ warnings: KhDraftWarning[]; sourceUrl?: string | null }>();
const emit = defineEmits<{ add: [] }>();
const { t } = useI18n();

const show = computed(() => props.warnings.some(warning => warning.kind === "no_steps"));
const href = computed(() => sourceHref(props.sourceUrl));
</script>
