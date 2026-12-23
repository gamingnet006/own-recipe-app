// KH: switches that save themselves at once (add-ons, "Mitteilungen"): two quick taps must not undo each other.
import type { Ref } from "vue";

/** Gives the function that changes SHOWN and stores it with SEND (true: the server took it). A change shows at once, so
 * the next tap builds on it. One request runs at a time and carries the newest value; when it fails and nothing newer
 * waits, SHOWN goes back to what the server last took. */
export function switchSaver<T>(shown: Ref<T>, send: (value: T) => Promise<boolean>) {
  let taken: T;
  let running = false;
  let changed = false;

  return async (value: T): Promise<void> => {
    if (!running) taken = shown.value;
    shown.value = value;
    changed = true;
    if (running) return; // the loop below sends it as soon as the current answer is there
    running = true;
    while (changed) {
      changed = false;
      const sent = shown.value;
      if (await send(sent)) taken = sent;
      else if (!changed) shown.value = taken;
    }
    running = false;
  };
}
