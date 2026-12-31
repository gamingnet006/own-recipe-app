<!-- KH: "Collections" (Mealie's cookbooks): the list of the collections; tapping one opens its recipes (Mealie's
cookbook page). Creating and reordering stay on Mealie's management page, reached from the ⋮ menu. -->
<template>
  <v-container class="narrow-container">
    <div class="d-flex align-center mb-2">
      <h1 class="text-h5 flex-grow-1">
        {{ $t("kh.collections.title") }}
      </h1>
      <BaseMenu
        v-if="menu.length"
        :activator="{ icon: $globals.icons.dotsVertical, text: '', event: 'menu' }"
        :children="menuButtons"
        @menu="router.push(manageTo)"
      />
    </div>

    <v-list v-if="rows.length" lines="one">
      <v-list-item v-for="row in rows" :key="row.id" :to="row.to" :prepend-icon="$globals.icons.pages" :title="row.name" />
    </v-list>
    <div v-else class="text-center text-medium-emphasis py-8">
      <p class="mb-4">
        {{ $t(online ? "kh.collections.empty" : "kh.connection.needs") }}
      </p>
      <v-btn v-if="canOrganize && online" color="primary" :prepend-icon="$globals.icons.createAlt" :to="`${manageTo}?new=1`">
        {{ $t("kh.collections.new") }}
      </v-btn>
    </div>
  </v-container>
</template>

<script setup lang="ts">
import { useCookbookStore } from "~/composables/store/use-cookbook-store";
import { useCookbookPreferences } from "~/composables/use-users/preferences";
import type { ButtonOption } from "~/components/global/BaseMenu.vue";
import { useKhOnline } from "../../../composables/use-kh-connection";
import { collectionMenu, collectionRows } from "../../../lib/collections";

definePageMeta({
  middleware: ["auth", "group-only"],
});

const { $globals } = useNuxtApp();
const i18n = useI18n();
const router = useRouter();
const auth = useMealieAuth();
const route = useRoute();
const { store } = useCookbookStore();
const online = useKhOnline(); // without a connection an empty list does not mean that there are none
const preferences = useCookbookPreferences();

const groupSlug = computed(() => (route.params.groupSlug as string) || auth.user.value?.groupSlug || "");
const manageTo = computed(() => `/g/${groupSlug.value}/cookbooks`);
const canOrganize = computed(() => !!auth.user.value?.canOrganize);
const rows = computed(() =>
  collectionRows(store.value ?? [], groupSlug.value, auth.user.value?.householdId, preferences.value.hideOtherHouseholds),
);
const menu = computed(() => collectionMenu("list", canOrganize.value));
const menuButtons = computed<ButtonOption[]>(() =>
  menu.value.map(entry => ({ event: entry.event, text: i18n.t(entry.text), icon: $globals.icons[entry.icon as keyof typeof $globals.icons] })),
);

useSeoMeta({ title: () => i18n.t("kh.collections.title") });
</script>
