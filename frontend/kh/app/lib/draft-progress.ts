// KH: the progress bar of a draft that is being recognized: how far along it is and how much time is left, from the
// stage the server reports (stage, stageSince, stageUntil). Pure, so it is tested without a page.
import type { KhDraft, KhDraftStage } from "./api/drafts";

/** Where each stage lies on the bar, in percent. Their order is the order of the recognition. */
const RANGES: Record<KhDraftStage, [number, number]> = {
  fetching: [0, 10],
  sound: [10, 25],
  transcribing: [25, 85],
  recipe: [85, 95], // stays below 100 until the draft is ready
};
/** How fast a stage without a predicted end fills up: it is about 63 % of the way after this many seconds. */
const SETTLE_SECONDS: Record<KhDraftStage, number> = { fetching: 10, sound: 20, transcribing: 120, recipe: 30 };
const MAX_FRACTION = 0.98; // a stage never claims to be finished before the next one starts

export interface DraftProgress {
  percent: number | null; // null: the stage is not known, the bar runs indeterminate
  stage: KhDraftStage | null;
  secondsLeft: number | null; // only while the stage's end is predicted
}

/** The progress of a working draft at NOW. Stage times come from the server (UTC); drafts without a stage give null. */
export function draftProgress(draft: Pick<KhDraft, "stage" | "stageSince" | "stageUntil">, now: Date): DraftProgress {
  const stage = draft.stage ?? null;
  if (!stage || !draft.stageSince) return { percent: null, stage, secondsLeft: null };
  const [from, to] = RANGES[stage];
  const elapsed = Math.max(0, (now.getTime() - new Date(draft.stageSince).getTime()) / 1000);
  const until = draft.stageUntil ? new Date(draft.stageUntil).getTime() : null;
  const total = until === null ? null : (until - new Date(draft.stageSince).getTime()) / 1000;
  const fraction = total && total > 0 ? elapsed / total : 1 - Math.exp(-elapsed / SETTLE_SECONDS[stage]);
  return {
    percent: Math.round(from + (to - from) * Math.min(fraction, MAX_FRACTION)),
    stage,
    secondsLeft: until === null ? null : Math.max(0, (until - now.getTime()) / 1000),
  };
}

/** The remaining time in words: "less than a minute" under 60 seconds, else the minutes rounded up. */
export function timeLeftText(seconds: number, t: (key: string, values?: Record<string, number>) => string): string {
  if (seconds < 60) return t("kh.drafts.left-less-than-minute");
  const n = Math.ceil(seconds / 60);
  return t(n === 1 ? "kh.drafts.left-minute" : "kh.drafts.left-minutes", { n });
}
