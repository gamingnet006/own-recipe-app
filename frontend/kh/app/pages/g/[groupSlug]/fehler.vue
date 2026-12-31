<!-- KH: "Gemeldete Fehler" (D97): the admins' list of their group's problem reports and tips, newest first, to tick
off, delete, copy as text for whoever fixes them, or pass on to the developers on GitHub. -->
<template>
  <v-container class="narrow-container">
    <BasePageTitle divider>
      <template #title>
        {{ $t("kh.report.list-title") }}
      </template>
    </BasePageTitle>

    <p v-if="loaded && !reports.length" class="text-body-1 text-medium-emphasis">
      {{ $t(failed ? "events.something-went-wrong" : "kh.report.none") }}
    </p>
    <v-switch
      v-if="reports.some(report => report.done)"
      v-model="showDone"
      :label="$t('kh.report.show-done')"
      color="primary"
      hide-details
      density="compact"
      class="mb-2"
    />
    <v-card v-for="report in shown" :key="report.id" class="mb-3" :class="{ 'kh-report-done': report.done }" variant="outlined">
      <v-card-item>
        <v-chip size="small" :color="report.kind === 'idea' ? 'primary' : 'error'" variant="tonal" class="mb-1">
          {{ $t(report.kind === "idea" ? "kh.report.kind-idea" : "kh.report.kind-bug") }}
        </v-chip>
        <v-card-title class="text-body-1 font-weight-bold">
          {{ $t("kh.report.by", { name: report.reporter, when: when(new Date(report.createdAt)) }) }}
        </v-card-title>
        <v-card-subtitle>
          {{ report.page ? `${report.page} · ` : "" }}{{ report.version }} · {{ report.device }}
        </v-card-subtitle>
      </v-card-item>
      <v-card-text>
        <p class="kh-report-text">
          {{ report.text }}
        </p>
        <a v-if="report.hasPhoto" :href="reportPhotoUrl(report.id)" target="_blank" rel="noopener">
          <v-img :src="reportPhotoUrl(report.id)" max-height="240" max-width="100%" class="mt-3 rounded" :alt="$t('kh.report.photo')" />
        </a>
      </v-card-text>
      <v-card-actions class="flex-wrap">
        <v-btn :prepend-icon="$globals.icons.contentCopy" @click="copy(report)">
          {{ $t("kh.report.copy") }}
        </v-btn>
        <v-btn :prepend-icon="$globals.icons.check" @click="mark(report)">
          {{ $t(report.done ? "kh.report.reopen" : "kh.report.done") }}
        </v-btn>
        <v-btn v-if="canForward" :prepend-icon="$globals.icons.openInNew" @click="forward(report)">
          {{ $t("kh.report.dev.button") }}
        </v-btn>
        <v-btn color="error" :prepend-icon="$globals.icons.delete" @click="remove(report)">
          {{ $t("general.delete") }}
        </v-btn>
      </v-card-actions>
    </v-card>
    <KhDevReportDialog v-model="devOpen" :start="devStart" />
  </v-container>
</template>

<script setup lang="ts">
import { useRequests } from "~/composables/api/api-client";
import { alert } from "~/composables/use-toast";
import { KhReportsApi, reportPhotoUrl, type KhReport } from "../../../lib/api/reports";
import { githubIssueUrl, reportAsText } from "../../../lib/reports";

definePageMeta({
  middleware: ["auth", "group-only", "admin-only"],
});

const i18n = useI18n();
const { $globals, $khFeatures } = useNuxtApp();
useSeoMeta({ title: i18n.t("kh.report.list-title") });

const api = new KhReportsApi(useRequests());
const reports = ref<KhReport[]>([]);
const loaded = ref(false);
const failed = ref(false);
const showDone = ref(false);
const shown = computed(() => reports.value.filter(report => showDone.value || !report.done));

const when = (date: Date) => date.toLocaleString(i18n.locale.value, { dateStyle: "medium", timeStyle: "short" });

onMounted(async () => {
  const { data } = await api.list();
  reports.value = data ?? [];
  failed.value = !data;
  loaded.value = true;
});

// passing on to the developers needs a source on GitHub (KH_SOURCE_URL)
const canForward = !!githubIssueUrl($khFeatures.sourceUrl, { kind: "bug", text: "", version: "", device: "" });
const devOpen = ref(false);
const devStart = ref({ kind: "bug" as KhReport["kind"], text: "", version: "", device: "" });

function forward(report: KhReport) {
  devStart.value = { kind: report.kind, text: report.text, version: report.version, device: report.device };
  devOpen.value = true;
}

async function copy(report: KhReport) {
  const text = reportAsText(report, (key, values) => i18n.t(key, values ?? {}), when);
  try {
    await navigator.clipboard.writeText(text);
    alert.success(i18n.t("kh.report.copied"));
  }
  catch {
    alert.error(i18n.t("kh.report.copy-failed"));
  }
}

async function mark(report: KhReport) {
  const { data } = await api.mark(report.id, !report.done);
  if (data) Object.assign(report, data);
}

async function remove(report: KhReport) {
  const { response } = await api.remove(report.id);
  if (response?.status === 204) reports.value = reports.value.filter(own => own.id !== report.id);
}
</script>

<style scoped>
.kh-report-text {
  white-space: pre-wrap;
}

.kh-report-done {
  opacity: 0.6;
}
</style>
