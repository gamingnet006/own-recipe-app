<!-- KH: records sound for the intake's audio source: while it runs the button shows the time and stops it; it stops by
itself at MAX_RECORDING_SECONDS. The recording is handed on as a file. -->
<template>
  <v-btn v-if="recorder" color="error" variant="tonal" :prepend-icon="$globals.icons.stop" @click="stop">
    {{ t("kh.drafts.record-stop", { time: formatTimeLeft(seconds) }) }}
  </v-btn>
  <v-btn v-else variant="tonal" :prepend-icon="$globals.icons.microphone" @click="start">
    {{ t(again ? "kh.drafts.record-again" : "kh.drafts.record") }}
  </v-btn>
</template>

<script setup lang="ts">
import { useI18n } from "vue-i18n";
import { formatTimeLeft } from "~~/kh/app/composables/use-kh-timers";
import { MAX_RECORDING_SECONDS, recordingFile } from "~~/kh/app/lib/recording";
import { alert } from "~/composables/use-toast";

defineProps<{ again: boolean }>();
const emit = defineEmits<{ recorded: [file: File] }>();
const { t } = useI18n();

const recorder = shallowRef<MediaRecorder | null>(null);
const seconds = ref(0);
let clock: ReturnType<typeof setInterval> | undefined;

/** Opens the microphone (the browser asks the first time) and records until Stop or the limit. */
async function start() {
  let stream: MediaStream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  }
  catch {
    alert.error(t("kh.drafts.record-denied"));
    return;
  }
  const chunks: Blob[] = [];
  const media = new MediaRecorder(stream);
  media.ondataavailable = event => chunks.push(event.data);
  media.onstop = () => {
    stream.getTracks().forEach(track => track.stop()); // the browser's microphone sign goes off
    emit("recorded", recordingFile(chunks, media.mimeType));
  };
  media.start();
  recorder.value = media;
  seconds.value = 0;
  clock = setInterval(() => {
    seconds.value += 1;
    if (seconds.value >= MAX_RECORDING_SECONDS) stop();
  }, 1000);
}

/** Ends the recording; the file follows once the browser has handed over the last piece. */
function stop() {
  clearInterval(clock);
  recorder.value?.stop();
  recorder.value = null;
}

onBeforeUnmount(stop); // leaving the page frees the microphone
</script>
