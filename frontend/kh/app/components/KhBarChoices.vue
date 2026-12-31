<!-- KH: what stands in the bar at the bottom of the phone (D116): four places, each with a list of everything that can
stand there; More keeps the last place. A change shows in the bar at once. -->
<template>
  <v-list rounded="lg" class="py-3 px-4">
    <p class="text-body-2 text-medium-emphasis mb-4">
      {{ $t("kh.nav.bar-hint") }}
    </p>
    <v-select
      v-for="place in BAR_PLACES"
      :key="place"
      :model-value="bar[place - 1] ?? ''"
      :items="items"
      :label="$t('kh.nav.bar-place', { place })"
      variant="outlined"
      density="comfortable"
      hide-details
      class="mb-3"
      @update:model-value="setPlace(place - 1, $event)"
    >
      <template #menu-footer>
        <KhScrollbar />
      </template>
    </v-select>
    <v-btn v-if="khSidebar.bar" variant="text" color="primary" @click="saveKhBar([])">
      {{ $t("kh.nav.bar-reset") }}
    </v-btn>
  </v-list>
</template>

<script setup lang="ts">
import { BAR_PLACES, barChoices, barTargets } from "../composables/use-kh-navigation";
import { khSidebar, saveKhBar } from "../composables/use-kh-sidebar";

const { $globals } = useNuxtApp();
const i18n = useI18n();
const route = useRoute();
const auth = useMealieAuth();
const groupSlug = computed(() => (route.params.groupSlug as string) || auth.user.value?.groupSlug || "");

const bar = computed(() => barTargets(groupSlug.value).slice(0, -1).map(target => target.key as string));
const items = computed(() => [
  ...(bar.value.length > 1 ? [{ value: "", title: i18n.t("kh.nav.bar-empty") }] : []), // the last entry stays
  ...barChoices(groupSlug.value).map(target => ({
    value: target.key as string,
    title: i18n.t(target.title),
    props: { prependIcon: ($globals.icons as Record<string, string>)[target.icon] },
  })),
]);

/** Puts KEY ("" for nothing) into PLACE (0 is the first) and saves: an entry that stands elsewhere swaps with the one it
 * replaces, and the entries behind a freed place move up. */
function setPlace(place: number, key: string) {
  const places = [...bar.value];
  const elsewhere = places.indexOf(key);
  if (elsewhere >= 0) places[elsewhere] = places[place] ?? "";
  places[place] = key;
  void saveKhBar(places.filter(Boolean));
}
</script>
