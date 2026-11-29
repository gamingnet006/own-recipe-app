<!-- KH: passing a problem or a tip on to the developers (D97): shows exactly what goes to GitHub, editable, warns that
it becomes public and opens GitHub's new-issue page filled in. The person sends it there with their own account;
nothing leaves Kochheft before that. -->
<template>
  <BaseDialog
    v-model="open"
    :title="$t('kh.report.dev.title')"
    :icon="$globals.icons.alertCircle"
    can-submit
    :submit-text="$t('kh.report.dev.open')"
    :submit-disabled="!ready"
    @submit="go"
  >
    <v-card-text>
      <v-btn-toggle v-model="kind" mandatory color="primary" density="comfortable" class="mb-3">
        <v-btn value="bug">
          {{ $t("kh.report.kind-bug") }}
        </v-btn>
        <v-btn value="idea">
          {{ $t("kh.report.kind-idea") }}
        </v-btn>
      </v-btn-toggle>
      <v-alert type="warning" variant="tonal" density="compact" class="mb-3">
        {{ $t("kh.report.dev.public") }}
      </v-alert>
      <v-textarea
        id="kh-dev-text"
        v-model="text"
        :label="$t(kind === 'idea' ? 'kh.report.what-idea' : 'kh.report.what')"
        auto-grow
        rows="4"
        variant="outlined"
      />
      <v-text-field id="kh-dev-version" v-model="version" :label="$t('kh.report.dev.version')" variant="outlined" density="compact" />
      <v-text-field id="kh-dev-device" v-model="device" :label="$t('kh.report.dev.device')" variant="outlined" density="compact" />
      <p class="text-caption text-medium-emphasis">
        {{ $t("kh.report.dev.account") }}
      </p>
      <v-checkbox id="kh-dev-confirm" v-model="understood" :label="$t('kh.report.dev.confirm')" color="primary" hide-details />
    </v-card-text>
  </BaseDialog>
</template>

<script setup lang="ts">
import type { KhReportKind } from "../lib/api/reports";
import { githubIssueUrl } from "../lib/reports";

// START: what the dialog opens with, e.g. a report from the admins' list or only the version on the About page
const props = defineProps<{ start: { kind: KhReportKind; text: string; version: string; device: string } }>();
const open = defineModel<boolean>({ required: true });

const { $globals, $khFeatures } = useNuxtApp();
const kind = ref<KhReportKind>("bug");
const text = ref("");
const version = ref("");
const device = ref("");
const understood = ref(false);

// every opening starts from START again, and the warning has to be ticked again
watch(open, (on) => {
  if (!on) return;
  ({ kind: kind.value, text: text.value, version: version.value, device: device.value } = props.start);
  understood.value = false;
}, { immediate: true });

const url = computed(() =>
  githubIssueUrl($khFeatures.sourceUrl, { kind: kind.value, text: text.value, version: version.value, device: device.value }),
);
const ready = computed(() => understood.value && !!text.value.trim() && !!url.value);

function go() {
  if (url.value) window.open(url.value, "_blank", "noopener");
}
</script>
