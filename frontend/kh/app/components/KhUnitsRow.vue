<!-- KH: the settings row "Einheiten": how units show in recipes (short, spelled out, as stored); kept on the account. -->
<template>
  <v-list-item :prepend-icon="$globals.icons.ruler" :title="$t('kh.units.title')">
    <p class="text-body-2 text-medium-emphasis text-wrap mb-3">
      {{ $t("kh.units.hint") }}
    </p>
    <v-btn-toggle
      :model-value="khUnitStyle ?? 'default'"
      mandatory
      density="compact"
      color="primary"
      variant="outlined"
      divided
      :aria-label="$t('kh.units.title')"
      @update:model-value="saveKhUnitStyle($event === 'default' ? null : $event)"
    >
      <v-btn v-for="value in CHOICES" :key="value" :value="value" size="small">
        {{ $t(`kh.units.${value}`) }}
      </v-btn>
    </v-btn-toggle>
  </v-list-item>
</template>

<script setup lang="ts">
import { saveKhUnitStyle } from "../composables/use-kh-sidebar";
import { khUnitStyle } from "../lib/unit-style";

const CHOICES = ["short", "long", "default"] as const;
</script>
