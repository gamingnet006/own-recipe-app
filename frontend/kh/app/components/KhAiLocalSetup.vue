<!-- KH: sets up a local AI such as Ollama (D107): the address, the models found there and the one to add. The editor
makes it like the Gemini preset and puts it first in the list, so the other providers stay as the reserve. -->
<template>
  <div>
    <p class="mb-3">
      {{ t("kh.ai.local.intro") }}
      <a :href="`${$khFeatures.sourceUrl}/blob/main/docs/kh/LOKALE-KI.md`" target="_blank" rel="noopener">{{ t("kh.ai.local.guide") }}</a>
    </p>
    <v-text-field
      v-model="baseUrl"
      :label="t('kh.ai.local.address')"
      :hint="t('kh.ai.local.address-hint')"
      persistent-hint
      class="mb-3"
      @update:model-value="models = []"
    />
    <v-btn variant="outlined" :loading="checking" :disabled="!baseUrl.trim()" @click="check">
      {{ t("kh.ai.local.check") }}
    </v-btn>
    <v-alert v-if="problem" type="warning" variant="tonal" density="compact" class="mt-3">
      {{ t(`kh.ai.local.${problem}`) }}
    </v-alert>
    <template v-if="models.length">
      <v-select
        v-model="model"
        :items="models"
        :label="t('kh.ai.local.model')"
        :hint="t('kh.ai.local.photos')"
        persistent-hint
        class="mt-4 mb-3"
      />
      <v-btn color="primary" :disabled="!model" @click="add">
        {{ t("kh.ai.local.add") }}
      </v-btn>
    </template>
  </div>
</template>

<script setup lang="ts">
import { useI18n } from "vue-i18n";
import type { AIProviderCreate } from "~/lib/api/types/group";
import { useKhAiApi } from "../composables/use-kh-ai";

const OLLAMA_HERE = "http://host.docker.internal:11434/v1"; // Ollama on the machine Kochheft runs on
const LOCAL_KEY = "local"; // Mealie needs a key, a local AI does not check it; not a secret

const emit = defineEmits<{ add: [provider: AIProviderCreate & { apiKey: string }] }>();
const { t } = useI18n();
const api = useKhAiApi();

const baseUrl = ref(OLLAMA_HERE);
const models = ref<string[]>([]);
const model = ref<string>();
const checking = ref(false);
const problem = ref<"unreachable" | "no-models" | null>(null);

/** Asks the address for its models: the choice, or what went wrong. */
async function check() {
  checking.value = true;
  problem.value = null;
  models.value = [];
  const { data } = await api.localModels(baseUrl.value.trim());
  checking.value = false;
  if (!data) problem.value = "unreachable";
  else if (!data.models.length) problem.value = "no-models";
  else [models.value, model.value] = [data.models, data.models[0]];
}

function add() {
  emit("add", { name: t("kh.ai.local.name"), model: model.value!, baseUrl: baseUrl.value.trim(), apiKey: LOCAL_KEY });
}
</script>
