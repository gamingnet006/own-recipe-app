<!-- KH: the bar at the bottom on phones and upright iPads (D38): recipes, the intake with its number of drafts,
the shopping list, the week and More, or what the person put there (D116), from the shared list of destinations. -->
<template>
  <v-bottom-navigation
    :model-value="active"
    grow
    color="primary"
    class="d-print-none"
    :style="{ '--kh-places': targets.length }"
    :aria-label="$t('kh.nav.main')"
  >
    <v-btn
      v-for="target in targets"
      :key="target.key"
      :value="target.key"
      :active="target.key === active"
      :to="target.to"
      :aria-current="target.key === active ? 'page' : undefined"
      :aria-label="target.key === 'intake' && count ? $t('kh.nav.intake-waiting', { count }, count) : undefined"
    >
      <v-badge v-if="target.key === 'intake' && count" :content="count" color="primary">
        <v-icon :icon="icon(target.icon)" />
      </v-badge>
      <v-icon v-else :icon="icon(target.icon)" />
      <span>{{ $t(target.title) }}</span>
    </v-btn>
  </v-bottom-navigation>
</template>

<script setup lang="ts">
import { activeTab, barTargets } from "../composables/use-kh-navigation";
import { useKhDraftCount } from "../composables/use-kh-drafts";

const { $globals } = useNuxtApp();
const route = useRoute();
const auth = useMealieAuth();
const { count } = useKhDraftCount();

const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");
const targets = computed(() => barTargets(groupSlug.value));
const active = computed(() => activeTab(route.path, groupSlug.value));

/** One of Mealie's icons by its name in the list of destinations. */
function icon(name: string): string {
  return ($globals.icons as Record<string, string>)[name] ?? "";
}
</script>

<style scoped>
/* Five tabs must fit a phone: Vuetify's 80 px minimum would overflow, so the tabs shrink with their labels. The longest
label ("Schlagwörter") is 6.7 times as wide as its type is high, so it fits with 100vw / 6.7 divided by the places */
.v-bottom-navigation :deep(.v-btn) {
  min-width: 0;
  padding-inline: 2px;
}
.v-bottom-navigation :deep(.v-btn span) {
  font-size: min(0.7rem, 14.5vw / var(--kh-places));
  white-space: nowrap;
}
</style>
