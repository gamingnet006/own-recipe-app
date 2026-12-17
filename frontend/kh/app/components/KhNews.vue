<!-- KH: "Neu in Kochheft" (D69): the cards of the versions NEWS lists, shown through KhCards with the version as the
header. Finishing or skipping emits "done". -->
<template>
  <KhCards
    v-model="open"
    :cards="cards"
    :heading="heading"
    :finish-label="$t('kh.news.done')"
    @done="emit('done')"
  />
</template>

<script setup lang="ts">
import { newsTextKey, type KhNewsVersion } from "~~/kh/app/lib/whats-new";

const props = defineProps<{ news: KhNewsVersion[] }>();
const open = defineModel<boolean>({ required: true });
const emit = defineEmits<{ done: [] }>();

const i18n = useI18n();
const { $globals } = useNuxtApp();
const icons = $globals.icons as Record<string, string>;

const cards = computed(() => props.news.flatMap(entry => entry.cards.map(card => ({
  icon: icons[card.icon] ?? "",
  title: i18n.t(`${newsTextKey(entry.version, card)}.title`),
  text: i18n.t(`${newsTextKey(entry.version, card)}.text`),
}))));
// Several versions in one run (an update skipped one): the header names the newest, which is the one that counts
const heading = computed(() => i18n.t("kh.news.title", { version: props.news[0]?.version ?? "" }));
</script>
