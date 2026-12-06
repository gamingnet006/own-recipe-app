<!-- KH: the progress bar of a draft being recognized: the stage in words, how far along it is and, where the server
can predict it, the time left. Drafts without a stage (older ones) get an indeterminate bar. -->
<template>
  <div class="kh-draft-progress">
    <v-progress-linear
      :model-value="progress.percent ?? 0"
      :indeterminate="progress.percent === null"
      color="primary"
      rounded
      height="6"
    />
    <div class="text-body-2 text-medium-emphasis text-wrap mt-1">
      {{ line }}
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import type { KhDraft } from "../lib/api/drafts";
import { draftProgress, timeLeftText } from "../lib/draft-progress";

const props = defineProps<{ draft: Pick<KhDraft, "stage" | "stageSince" | "stageUntil"> }>();
const { t } = useI18n();

// the server is asked every few seconds; in between the bar and the time left move by the clock
const now = ref(new Date());
let timer: ReturnType<typeof setInterval> | undefined;
onMounted(() => {
  timer = setInterval(() => (now.value = new Date()), 1000);
});
onBeforeUnmount(() => clearInterval(timer));

const progress = computed(() => draftProgress(props.draft, now.value));
const line = computed(() => {
  if (!progress.value.stage) return t("kh.drafts.status.working");
  const stage = t(`kh.drafts.stage.${progress.value.stage}`);
  return progress.value.secondsLeft === null ? stage : `${stage}, ${timeLeftText(progress.value.secondsLeft, t)}`;
});
</script>
