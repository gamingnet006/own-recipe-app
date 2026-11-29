<!-- KH: "Fehler melden" (D97): anyone tells the admins what went wrong, or a tip, with an optional photo. Page,
version and device go along; a red hint's "Report" button fills in its message and the page it came from. -->
<template>
  <v-container class="narrow-container">
    <BasePageTitle divider>
      <template #title>
        {{ $t("kh.report.title") }}
      </template>
    </BasePageTitle>

    <v-alert v-if="sent" type="success" variant="tonal" class="mb-4">
      {{ $t("kh.report.thanks") }}
    </v-alert>
    <v-form v-else @submit.prevent="send">
      <v-btn-toggle v-model="kind" mandatory color="primary" density="comfortable" class="mb-3">
        <v-btn value="bug">
          {{ $t("kh.report.kind-bug") }}
        </v-btn>
        <v-btn value="idea">
          {{ $t("kh.report.kind-idea") }}
        </v-btn>
      </v-btn-toggle>
      <p class="text-body-2 text-medium-emphasis mb-3">
        {{ $t(kind === "idea" ? "kh.report.hint-idea" : "kh.report.hint") }}
      </p>
      <v-textarea
        id="kh-report-text"
        v-model="text"
        :label="$t(kind === 'idea' ? 'kh.report.what-idea' : 'kh.report.what')"
        :counter="MAX_TEXT"
        :maxlength="MAX_TEXT"
        auto-grow
        rows="5"
        variant="outlined"
        autofocus
      />
      <v-file-input
        id="kh-report-photo"
        v-model="photo"
        :label="$t('kh.report.photo')"
        accept="image/*"
        :prepend-icon="$globals.icons.fileImage"
        variant="outlined"
        clearable
      />
      <p class="text-caption text-medium-emphasis mb-4">
        {{ $t("kh.report.goes-along") }}
      </p>
      <v-btn type="submit" color="primary" block :loading="busy" :disabled="!text.trim()">
        {{ $t("kh.report.send") }}
      </v-btn>
    </v-form>
  </v-container>
</template>

<script setup lang="ts">
import { useRequests } from "~/composables/api/api-client";
import { alert } from "~/composables/use-toast";
import { KhReportsApi, type KhReportKind } from "../../../lib/api/reports";
import { reportPrefill } from "../../../lib/reports";

definePageMeta({
  middleware: ["auth", "group-only"],
});

const MAX_TEXT = 2000; // as mealie/kh/reports/service.py
const i18n = useI18n();
const { $globals } = useNuxtApp();
useSeoMeta({ title: i18n.t("kh.report.title") });

const prefill = reportPrefill(useRoute().query, (key, values) => i18n.t(key, values ?? {}));
const kind = ref<KhReportKind>("bug");
const text = ref(prefill.text);
const photo = ref<File | File[] | null>(null);
const busy = ref(false);
const sent = ref(false);
const api = new KhReportsApi(useRequests());

async function send() {
  if (!text.value.trim() || busy.value) return;
  busy.value = true;
  const form = new FormData();
  form.append("kind", kind.value);
  form.append("text", text.value);
  form.append("page", prefill.page || document.referrer.replace(location.origin, ""));
  const file = Array.isArray(photo.value) ? photo.value[0] : photo.value;
  if (file) form.append("file", file);
  const { error } = await api.create(form);
  busy.value = false;
  if (error) alert.error(i18n.t("kh.report.failed"));
  else sent.value = true;
}
</script>
