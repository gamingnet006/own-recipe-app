<!-- KH: a scroll bar that is always there beside a long selection list, to drag or to tap. An iPhone shows its own one only
while the list moves, so a long list looks as if it ended. For the slot "menu-footer" of v-autocomplete and v-select. -->
<template>
  <!-- hidden from screen readers, which move through the list itself; mousedown would take the focus from the field -->
  <div
    v-show="size < 1"
    ref="bar"
    class="kh-scrollbar"
    aria-hidden="true"
    @mousedown.prevent
    @pointerdown="grab"
    @pointermove="drag"
  >
    <div class="kh-scrollbar__handle" :style="{ height: `${size * 100}%`, top: `${top * 100}%` }" />
  </div>
</template>

<script setup lang="ts">
import { useEventListener, useMutationObserver, useResizeObserver } from "@vueuse/core";

const MIN_SIZE = 0.12; // so a finger still finds the handle of a very long list

const bar = ref<HTMLElement>();
const list = shallowRef<HTMLElement>();
const size = ref(1); // of the handle and where it begins, both as parts of the bar's length
const top = ref(0);
let grip = 0; // where on the handle the finger holds it

/** How far the list can scroll, in pixels. */
const range = () => list.value!.scrollHeight - list.value!.clientHeight;

/** Puts the handle where the list is. */
function follow() {
  size.value = range() > 0 ? Math.max(list.value!.clientHeight / list.value!.scrollHeight, MIN_SIZE) : 1;
  top.value = range() > 0 ? list.value!.scrollTop / range() * (1 - size.value) : 0;
}

/** Where on the bar the finger is, from 0 to 1. */
function position(event: PointerEvent) {
  const box = bar.value!.getBoundingClientRect();
  return (event.clientY - box.top) / box.height;
}

/** Takes hold of the handle; a tap beside it brings its middle to the finger. */
function grab(event: PointerEvent) {
  bar.value!.setPointerCapture(event.pointerId);
  const onHandle = position(event) - top.value;
  grip = onHandle >= 0 && onHandle <= size.value ? onHandle : size.value / 2;
  drag(event);
}

/** Moves the list along with the finger that holds the handle. */
function drag(event: PointerEvent) {
  if (bar.value!.hasPointerCapture(event.pointerId)) list.value!.scrollTop = (position(event) - grip) / (1 - size.value) * range();
}

onMounted(() => (list.value = bar.value!.closest(".v-sheet")!.querySelector<HTMLElement>(".v-list")!));
useEventListener(list, "scroll", follow, { passive: true });
useResizeObserver(list, follow);
useMutationObserver(list, follow, { childList: true, subtree: true, attributes: true, attributeFilter: ["style"] }); // while searching
</script>

<style>
.kh-scrollbar {
  position: absolute;
  inset-block: 4px;
  right: 0;
  width: 24px;
  touch-action: none;
  cursor: pointer;
}
.kh-scrollbar__handle {
  position: absolute;
  right: 4px;
  width: 8px;
  border-radius: 4px;
  background: rgba(var(--v-theme-on-surface), 0.5);
}
/* only one bar where the browser shows its own, too */
.v-sheet:has(> footer > .kh-scrollbar) > .v-list {
  scrollbar-width: none;
}
.v-sheet:has(> footer > .kh-scrollbar) > .v-list::-webkit-scrollbar {
  display: none;
}
</style>
