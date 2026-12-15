<!-- KH: the note at the top of a draft the caption reader read without asking the AI (D106): if something looks wrong,
the AI can read the same text again (the page starts that). -->
<template>
  <v-alert v-if="show" type="info" variant="tonal" class="mb-4" :title="t('kh.drafts.no-ai-banner.title')">
    <p>{{ t("kh.drafts.no-ai-banner.body") }}</p>
    <v-btn variant="outlined" class="mt-3" @click="emit('ai')">
      {{ t("kh.drafts.no-ai-banner.read") }}
    </v-btn>
  </v-alert>
</template>

<script setup lang="ts">
import { useI18n } from "vue-i18n";
import type { KhDraftWarning } from "../lib/api/drafts";

const props = defineProps<{ warnings: KhDraftWarning[] }>();
const emit = defineEmits<{ ai: [] }>();
const { t } = useI18n();

const show = computed(() => props.warnings.some(warning => warning.kind === "read_without_ai"));
</script>
