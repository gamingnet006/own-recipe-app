<!-- KH: which AI read the draft and whether the text stayed in the home network (D107); nothing for a draft read
without AI. -->
<template>
  <p v-if="aiModel" class="text-body-2 text-medium-emphasis mb-4">
    {{ t(`kh.drafts.read-by.${place}`, { model: aiModel }) }}
  </p>
</template>

<script setup lang="ts">
import { useI18n } from "vue-i18n";

const props = defineProps<{ aiModel: string | null; aiLocal: boolean | null }>();
const { t } = useI18n();

const place = computed(() => (props.aiLocal === null ? "unknown" : props.aiLocal ? "local" : "internet"));
</script>
