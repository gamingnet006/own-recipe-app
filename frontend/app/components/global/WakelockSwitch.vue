<template>
  <!-- KH: flex-wrap puts the hint below the switch -->
  <div
    v-if="wakeIsSupported"
    class="d-print-none d-flex flex-wrap px-2"
    :class="$vuetify.display.smAndDown ? 'justify-center' : 'justify-end'"
  >
    <v-switch
      v-model="wakeLock"
      color="primary"
      :label="$t('recipe.screen-awake')"
    />
    <!-- KH: the device refused, for example to save battery -->
    <p v-if="refused" class="w-100 text-body-medium text-medium-emphasis">
      {{ $t("kh.cook.lock-hint") }}
    </p>
  </div>
</template>

<script setup lang="ts">
import { useWakeLock } from "@vueuse/core";
import { useUserExperiencePreferences } from "~/composables/use-users/preferences";

const { isSupported: wakeIsSupported, isActive, request, release } = useWakeLock();
const userExperiencePreferences = useUserExperiencePreferences();
const refused = ref(false); // KH: the device said no, the hint above shows

function handleLock() {
  if (userExperiencePreferences.value.lockScreen) {
    lockScreen();
  }
  else {
    unlockScreen();
  }
}

const wakeLock = computed({
  get: () => userExperiencePreferences.value.lockScreen,
  set: () => {
    userExperiencePreferences.value.lockScreen = !userExperiencePreferences.value.lockScreen;
    handleLock();
  },
});
async function lockScreen() {
  if (wakeIsSupported) {
    console.debug("Wake Lock Requested");
    refused.value = await request("screen").then(() => false, () => true); // KH: was an unhandled error
  }
}
async function unlockScreen() {
  if (wakeIsSupported || isActive.value) {
    console.debug("Wake Lock Released");
    refused.value = false; // KH: switched off, the hint goes
    await release();
  }
}
onMounted(() => handleLock());
onUnmounted(() => unlockScreen());
</script>
