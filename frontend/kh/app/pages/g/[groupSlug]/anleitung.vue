<!-- KH: "More > Help > Short guide" (D109): how to use Kochheft in a few plain lines per task, to read and to print.
The sections come from lib/guide.ts, their texts from kh.guide.sections (one line of the text per list item). -->
<template>
  <v-container class="narrow-container">
    <BasePageTitle divider>
      <template #title>
        {{ $t("kh.guide.title") }}
      </template>
    </BasePageTitle>

    <p class="mb-4">
      {{ $t("kh.guide.intro") }}
    </p>
    <v-btn class="mb-6 d-print-none" :prepend-icon="$globals.icons.printer" @click="print">
      {{ $t("general.print") }}
    </v-btn>

    <section v-for="section in sections" :key="section.key" class="kh-guide-section mb-6">
      <h2 class="text-h6 mb-2 d-flex align-center">
        <v-icon class="mr-2 d-print-none" :icon="icons[section.icon]" />
        {{ $t(`kh.guide.sections.${section.key}.title`) }}
      </h2>
      <ul class="ml-6">
        <li v-for="(line, index) in lines(section.key)" :key="index" class="mb-1">
          {{ line }}
        </li>
      </ul>
    </section>
  </v-container>
</template>

<script setup lang="ts">
import { khAddons } from "~~/kh/app/composables/use-kh-addons";
import { guideSections } from "~~/kh/app/lib/guide";

definePageMeta({
  middleware: ["auth", "group-only"],
});

const i18n = useI18n();
const { $globals } = useNuxtApp();
const icons = $globals.icons as Record<string, string>;
const sections = computed(() => guideSections(khAddons.enabled));
useSeoMeta({ title: i18n.t("kh.guide.title") });

/** The lines of a section: its text holds one per line break. */
function lines(key: string): string[] {
  return i18n.t(`kh.guide.sections.${key}.text`).split("\n");
}

function print() {
  window.print();
}
</script>

<style scoped>
/* a section stays on one page when printed */
.kh-guide-section {
  break-inside: avoid;
}
</style>
