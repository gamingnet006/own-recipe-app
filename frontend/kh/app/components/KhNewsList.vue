<!-- KH: the news as a list whose lines open with a tap, so there is nothing to click through (D121): every version, for
More and the about page, or, when UNSEEN is given, the one summary for somebody who was away for long. Closing emits
"done". -->
<template>
  <BaseDialog
    v-model="open"
    :title="$t(unseen ? 'kh.news.summary-title' : 'kh.news.menu')"
    :icon="$globals.icons.star"
    width="100%"
    max-width="640"
    disable-submit-on-enter
    @close="emit('done')"
  >
    <div class="pa-4 d-flex flex-column ga-4">
      <p v-if="unseen" class="text-body-large mb-0">
        {{ $t("kh.news.summary") }}
      </p>
      <section v-for="group in groups" :key="group.heading">
        <h3 v-if="group.heading" class="text-title-medium mb-2">
          {{ group.heading }}
        </h3>
        <v-expansion-panels variant="accordion">
          <v-expansion-panel v-for="{ version, card } in group.lines" :key="version + card.key">
            <v-expansion-panel-title>
              <v-icon :icon="icons[card.icon]" color="primary" class="mr-3" />
              {{ $t(`${newsTextKey(version, card)}.title`) }}
            </v-expansion-panel-title>
            <v-expansion-panel-text>{{ $t(`${newsTextKey(version, card)}.text`) }}</v-expansion-panel-text>
          </v-expansion-panel>
        </v-expansion-panels>
      </section>
    </div>
    <template #card-actions>
      <v-spacer />
      <v-btn color="primary" variant="flat" size="large" @click="open = false">
        {{ $t("kh.news.done") }}
      </v-btn>
    </template>
  </BaseDialog>
</template>

<script setup lang="ts">
import { khAddons } from "~~/kh/app/composables/use-kh-addons";
import { forAddons, type KhNewsVersion, newsSummary, newsTextKey, WHATS_NEW } from "~~/kh/app/lib/whats-new";

const props = defineProps<{ unseen?: KhNewsVersion[] }>();
const open = defineModel<boolean>({ required: true });
const emit = defineEmits<{ done: [] }>();

const i18n = useI18n();
const auth = useMealieAuth();
const { $globals } = useNuxtApp();
const icons = $globals.icons as Record<string, string>;

/** The lines under their headings: one group per version, or the summary as a single group without a heading. */
const groups = computed(() => props.unseen
  ? [{ heading: "", lines: newsSummary(props.unseen) }]
  : forAddons(WHATS_NEW, khAddons.enabled, !!auth.user.value?.admin).map(({ version, date, cards }) => ({
      heading: i18n.t("kh.news.version", { version, date: i18n.d(new Date(`${date}T00:00`), { dateStyle: "long" }) }),
      lines: cards.map(card => ({ version, card })),
    })));
</script>
