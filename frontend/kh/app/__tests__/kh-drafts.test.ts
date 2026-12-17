// KH: tests for the drafts UI logic (phase 2): which Mealie import pages lead to the intake, the review
// layout on phone and iPad, the texts, the drafts counter, and how the list and the review behave.
import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, test, vi } from "vitest";
import { defineComponent, h } from "vue";
import type { KhDraft, KhDraftWarning, KhFileImport, KhOrigin } from "../lib/api/drafts";
import type { RecipeOut } from "~/lib/api/types/recipe";
import {
  approveTarget,
  bulkApprovable,
  bulkChanges,
  draftTitle,
  errorText,
  fileSummary,
  importRedirectTarget,
  asksForTextInstead,
  isVideoLink,
  NO_AI_ERROR,
  originLabel,
  sourceKey,
  sourceKind,
  pollingNeeded,
  recipeChanges,
  requestError,
  resumeWhen,
  reviewLayout,
  setYieldNumber,
  useKhDraftCount,
  useKhPolling,
  warningTarget,
  waitingCount,
  yieldNumber,
} from "../composables/use-kh-drafts";
import de from "../../lang/de-DE.json";
import en from "../../lang/en-US.json";

const getMock = vi.hoisted(() => vi.fn());

vi.mock("~/composables/api/api-client", () => ({ useRequests: () => ({ get: getMock }) }));

const t = (key: string) => key;

function mountPage(load: () => Promise<boolean>) {
  return mount(defineComponent({
    setup() {
      useKhPolling(load);
      return () => h("div");
    },
  }));
}

function keys(messages: object, prefix = ""): string[] {
  return Object.entries(messages)
    .flatMap(([key, value]) => (typeof value === "object" ? keys(value, `${prefix}${key}.`) : [`${prefix}${key}`]))
    .sort();
}

afterEach(() => {
  getMock.mockReset();
});

describe("importRedirectTarget", () => {
  test("sends Mealie's import pages to the intake", () => {
    for (const page of ["url", "ai", "image", "html", "bulk"]) {
      expect(importRedirectTarget(`/g/familie/r/create/${page}`)).toBe("/g/familie/drafts");
    }
    expect(importRedirectTarget("/g/familie/r/create/ai/")).toBe("/g/familie/drafts");
  });

  test("the old intake address leads to the intake on the drafts page", () => {
    expect(importRedirectTarget("/g/familie/drafts/new")).toBe("/g/familie/drafts");
    expect(importRedirectTarget("/g/familie/drafts/new/")).toBe("/g/familie/drafts");
  });

  test("leaves the intake, a draft's review, typing a recipe yourself and the zip import alone", () => {
    expect(importRedirectTarget("/g/familie/drafts")).toBeNull();
    expect(importRedirectTarget("/g/familie/drafts/abc")).toBeNull();
    expect(importRedirectTarget("/g/familie/r/create/new")).toBeNull();
    expect(importRedirectTarget("/g/familie/r/create/zip")).toBeNull();
  });
});

describe("asksForTextInstead", () => {
  test("a video link needs text or a photo, unless the video helper is set up", () => {
    expect(asksForTextInstead("https://youtu.be/1", false)).toBe(true);
    expect(asksForTextInstead("https://youtu.be/1", true)).toBe(false);
    expect(asksForTextInstead("https://example.org/kuchen", false)).toBe(false);
    // D111: the YouTube API reads YouTube links only
    expect(asksForTextInstead("https://youtu.be/1", false, true)).toBe(false);
    expect(asksForTextInstead("https://www.instagram.com/reel/1", false, true)).toBe(true);
  });
});

describe("isVideoLink", () => {
  test("links to video sites and their subdomains are video links", () => {
    for (const url of ["https://www.instagram.com/reel/x", "https://vm.tiktok.com/a", "https://youtu.be/1",
      "https://m.youtube.com/watch?v=1", "https://fb.watch/x", "https://facebook.com/reel/1", "youtube.com/watch?v=1"]) {
      expect(isVideoLink(url)).toBe(true);
    }
  });

  test("other links and look-alikes are not", () => {
    for (const url of ["https://example.org/testkuchen", "https://example.org/instagram.com",
      "https://notyoutube.com/x", "", "not a link"]) {
      expect(isVideoLink(url)).toBe(false);
    }
  });

  test("the video link text is in both languages", () => {
    expect(de.kh.drafts.error.video_link).toBe(
      "Videos lädt Kochheft nicht herunter. Füge die Beschreibung ein oder lade einen Screenshot hoch.",
    );
    expect(errorText("video_link", t)).toBe("kh.drafts.error.video_link");
  });
});

describe("texts", () => {
  test("an unknown error code gets the general error text", () => {
    expect(errorText("quota_exceeded", t)).toBe(t("kh.drafts.error.quota_exceeded"));
    expect(errorText("something_new", t)).toBe(t("kh.drafts.error.unknown"));
  });

  test("without an AI provider, whoever cannot manage it is told to ask the admin (D76)", () => {
    expect(errorText(NO_AI_ERROR, t)).toBe("kh.drafts.error.ai_not_configured");
    expect(errorText(NO_AI_ERROR, t, false)).toBe("kh.drafts.error.ai_not_configured_member");
    expect(errorText("quota_exceeded", t, false)).toBe("kh.drafts.error.quota_exceeded");
    expect(de.kh.drafts.error.ai_not_configured_member).toBe("Frag den Admin, eine KI einzurichten.");
  });

  test("the one number of \"Ergibt 12 Muffins\" is the yield amount, else the servings, and is saved as both (D76)", () => {
    expect(yieldNumber({ recipeServings: 4, recipeYieldQuantity: 12 })).toBe(12);
    expect(yieldNumber({ recipeServings: 4, recipeYieldQuantity: 0 })).toBe(4);
    const changes = { recipeServings: 4, recipeYieldQuantity: 12 };
    setYieldNumber(changes, 6);
    expect(changes).toEqual({ recipeServings: 6, recipeYieldQuantity: 6 });
  });

  test("the recording errors have their own texts, a recording is titled by its file name", () => {
    for (const code of ["whisper_unreachable", "whisper_timeout", "whisper_failed", "video_helper_unreachable", "video_helper_failed", "media_too_large", "media_not_configured", "not_audio_video"]) {
      expect(errorText(code, t)).toBe(`kh.drafts.error.${code}`);
    }
    expect(draftTitle({ recipe: null, sourceUrl: null, sourceNote: "oma.m4a", sourceText: null } as KhDraft)).toBe("oma.m4a");
  });

  test("the file import errors have their own texts and the summary names what was left out", () => {
    for (const code of ["file_too_large", "zip_too_large", "broken_zip"]) expect(errorText(code, t)).toBe(`kh.drafts.error.${code}`);
    const word = (key: string, arg?: number | Record<string, unknown>) => `${key}:${typeof arg === "object" ? JSON.stringify(arg) : arg ?? ""}`;
    const made = { created: [{}, {}, {}], skipped: [] } as unknown as KhFileImport;
    expect(fileSummary(made, word)).toBe("kh.drafts.file-created:3");
    const some = { ...made, skipped: [{ name: "Suppe.txt", reason: "too_large" }] };
    expect(fileSummary(some, word)).toBe(
      "kh.drafts.file-created:3, kh.drafts.file-skipped:{\"n\":1,\"list\":\"Suppe.txt (kh.drafts.skip.too_large:)\"}",
    );
  });

  test("the origin names the source, the day and who added it", () => {
    const origin = { sourceType: "image", createdAt: "2026-10-31T09:30:00", userName: "Alex" } as KhOrigin;
    const day = () => "31.10.2026";
    expect(originLabel(origin, t, day)).toBe("kh.drafts.origin.image · 31.10.2026 · Alex");
    expect(originLabel({ ...origin, userName: "" }, t, day)).toBe("kh.drafts.origin.image · 31.10.2026");
  });

  test("a video link says its site although the draft is a text inside", () => {
    const origin = { sourceType: "text", sourceUrl: "https://www.youtube.com/watch?v=x", createdAt: "2026-10-31T09:30:00", userName: "" };
    expect(originLabel(origin as KhOrigin, t, () => "31.10.2026")).toBe("kh.drafts.origin.youtube · 31.10.2026");
    expect(sourceKind("https://vm.tiktok.com/abc")).toBe("tiktok");
    expect(sourceKind("https://youtu.be/abc")).toBe("youtube");
    expect(sourceKind("https://www.instagram.com/reel/x")).toBe("instagram");
    expect(sourceKind("https://fb.watch/x")).toBe("facebook");
    expect(sourceKind("https://www.pinterest.de/pin/1")).toBe("pinterest");
    expect(sourceKind("https://pin.it/x")).toBe("pinterest");
    expect(sourceKind("https://chefkoch.de/rezepte/1")).toBeNull();
    expect(sourceKind(null)).toBeNull();
    expect(sourceKey({ sourceType: "text", sourceUrl: "https://youtu.be/a" })).toBe("kh.drafts.origin.youtube");
    expect(sourceKey({ sourceType: "text", sourceUrl: null })).toBe("kh.drafts.source.text");
  });

  test("German and English have the same texts", () => {
    expect(keys(de)).toEqual(keys(en));
  });
});

test("the review puts original and result side by side from iPad width", () => {
  expect(reviewLayout(390)).toBe("stacked");
  expect(reviewLayout(768)).toBe("side");
  expect(reviewLayout(820)).toBe("side");
});

describe("useKhDraftCount", () => {
  test("counts the open drafts and keeps the number when loading fails", async () => {
    const { count, refresh } = useKhDraftCount();
    getMock.mockResolvedValue({ data: [{ id: "a" }, { id: "b" }], error: null });
    await refresh();
    expect(count.value).toBe(2);

    getMock.mockResolvedValue({ data: null, error: new Error("offline") });
    await refresh();
    expect(count.value).toBe(2);
  });

  test("a failed draft is not counted: it needs no review (D76)", async () => {
    getMock.mockResolvedValue({ data: [{ id: "a", status: "ready" }, { id: "b", status: "failed" }, { id: "c", status: "working" }], error: null });
    await useKhDraftCount().refresh();
    expect(useKhDraftCount().count.value).toBe(2);
    expect(waitingCount([])).toBe(0);
  });

  test("all at once takes the ready drafts without any hint, nothing else", () => {
    const list = [
      { id: "a", status: "ready", warnings: [] },
      { id: "b", status: "ready", warnings: [{ kind: "amount_unparsed", name: "x" }] },
      { id: "c", status: "working", warnings: [] },
      { id: "d", status: "waiting", warnings: [] },
      { id: "e", status: "ready", warnings: [] },
      { id: "f", status: "ready", warnings: [{ kind: "read_without_ai", name: "" }] }, // a note, not a hint (D106)
      { id: "g", status: "ready", warnings: [{ kind: "several_dishes", name: "2" }] }, // a note too (D110)
    ] as KhDraft[];
    expect(bulkApprovable(list).map(draft => draft.id)).toEqual(["a", "e", "f", "g"]);
  });

  test("a draft saved without opening it keeps what was recognized and gets its folder's category", () => {
    const kuchen = { id: "c1", name: "Kuchen", slug: "kuchen" };
    const recipe = { recipeServings: 4, recipeCategory: [{ id: "c2", name: "Party", slug: "party" }], tags: [] } as unknown as RecipeOut;
    const draft = { id: "a", status: "ready", warnings: [], folder: "kuchen", recipe } as unknown as KhDraft;
    expect(bulkChanges(draft, [kuchen], true).recipeCategory).toEqual([{ id: "c2", name: "Party", slug: "party" }, kuchen]);
    expect(bulkChanges({ ...draft, folder: null }, [kuchen], true).recipeCategory).toEqual([{ id: "c2", name: "Party", slug: "party" }]);
    expect(bulkChanges(draft, [kuchen], true).recipeServings).toBe(4);
  });

  test("a draft waiting for AI quota is not counted either: there is nothing to review yet (D98)", () => {
    expect(waitingCount([{ status: "waiting" }, { status: "ready" }] as KhDraft[])).toBe(1);
  });

  test("a waiting draft says when it goes on: today, tomorrow or on a date (D98)", () => {
    const t = (key: string, values?: Record<string, string>) => [key, ...Object.values(values ?? {})].join(" ");
    const now = new Date(2026, 10, 29, 12, 0);
    const at = (day: number, hour: number) => new Date(2026, 10, day, hour, 30).toISOString();
    expect(resumeWhen(at(29, 14), now, "de-DE", t)).toBe("kh.drafts.when-today 14:30");
    expect(resumeWhen(at(30, 9), now, "de-DE", t)).toBe("kh.drafts.when-tomorrow 09:30");
    expect(resumeWhen(at(2 + 30, 9), now, "de-DE", t)).toBe("kh.drafts.when-date 2.12. 09:30");
  });

  test("is shared by the menu and the pages", async () => {
    getMock.mockResolvedValue({ data: [{ id: "a" }], error: null });
    await useKhDraftCount().refresh();
    expect(useKhDraftCount().count.value).toBe(1);
  });
});

describe("drafts list and review", () => {
  test("a draft is named by its recipe, else its link, else the start of its text", () => {
    expect(draftTitle({ recipe: { name: "Testkuchen" } } as KhDraft)).toBe("Testkuchen");
    expect(draftTitle({ recipe: null, sourceUrl: "https://example.org/x" } as KhDraft)).toBe("example.org/x");
    expect(draftTitle({ recipe: null, sourceUrl: null, sourceText: "Testkuchen\n200 g Mehl" } as KhDraft)).toBe("Testkuchen");
    expect(draftTitle({ recipe: null, sourceUrl: null, sourceText: "a".repeat(80) } as KhDraft)).toBe(`${"a".repeat(60)}…`);
  });

  test("the list reloads while a draft is being recognized", () => {
    expect(pollingNeeded([{ status: "ready" }, { status: "working" }] as KhDraft[])).toBe(true);
    expect(pollingNeeded([{ status: "ready" }, { status: "failed" }] as KhDraft[])).toBe(false);
  });

  test("the review starts from the recognized servings and yield", () => {
    const recognized = { recipeServings: 4, recipeYieldQuantity: 1, recipeYield: "Springform Ø 26 cm" } as RecipeOut;
    expect(recipeChanges(recognized)).toEqual({ ...recognized, linkedSteps: [], tags: [], recipeCategory: [] });
    expect(recipeChanges(null)).toEqual({
      recipeServings: 0, recipeYieldQuantity: 0, recipeYield: "", linkedSteps: [], tags: [], recipeCategory: [],
    });
  });

  test("the review starts with the group's categories the AI chose", () => {
    const auflauf = { id: "c1", name: "Auflauf", slug: "auflauf" };
    const recognized = { recipeCategory: [auflauf, { id: null, name: "Neu" }] } as unknown as RecipeOut;
    expect(recipeChanges(recognized).recipeCategory).toEqual([auflauf]);
  });

  test("the review starts with the step links the recognition made", () => {
    const link = { step: 0, start: 0, end: 5, text: "250 g", referenceId: "r", fraction: 1 };
    const stepAmounts = [{ ...link, linked: true }, { ...link, linked: false }, { ...link, linked: true }];
    const recognized = { khAmounts: { extras: [], stepAmounts } } as unknown as RecipeOut;
    expect(recipeChanges(recognized).linkedSteps).toEqual([0, 2]);
  });

  test("approving opens the recipe, in edit mode if asked", () => {
    expect(approveTarget("testkuchen", "familie", false)).toBe("/g/familie/r/testkuchen");
    expect(approveTarget("testkuchen", "familie", true)).toBe("/g/familie/r/testkuchen?edit=true");
    const id = "0b1c2d3e-4f50-6172-8394-a5b6c7d8e9f0";
    expect(approveTarget("testkuchen", "familie", true, id)).toBe(`/g/familie/r/testkuchen?edit=true&khDraft=${id}`);
    expect(approveTarget("testkuchen", "familie", false, id)).toBe("/g/familie/r/testkuchen");
    // the no-steps banner opens the editor at the steps
    expect(approveTarget("testkuchen", "familie", true, id, "steps")).toBe(`/g/familie/r/testkuchen?edit=true&khDraft=${id}&khFocus=steps`);
  });

  test("amount warnings link nowhere", () => {
    const hint = { kind: "amount_unusual", name: "6000 g Mehl", recipeSlug: null, draftId: null } as KhDraftWarning;
    expect(warningTarget(hint, "g")).toBe("");
  });

  test("a hint links to the recipe or to the other draft", () => {
    const hint = { kind: "duplicate_link", name: "Testkuchen", recipeSlug: null, draftId: "d1" } as KhDraftWarning;
    expect(warningTarget(hint, "familie")).toBe("/g/familie/drafts/d1");
    expect(warningTarget({ ...hint, recipeSlug: "testkuchen", draftId: null }, "familie")).toBe("/g/familie/r/testkuchen");
  });

  test("a failed request gives its code, anything else counts as unknown", () => {
    const conflict = { response: { data: { detail: { code: "duplicates", warnings: [] } } } };
    expect(requestError(conflict)).toEqual({ code: "duplicates", warnings: [] });
    expect(requestError({ response: { data: { detail: "Not Found" } } }).code).toBe("unknown");
    expect(requestError(new Error("offline")).code).toBe("unknown");
  });

  test("a 413 from a proxy in front of the app counts as a too big recording", () => {
    expect(requestError({ response: { status: 413, data: "<html>Payload Too Large</html>" } }).code).toBe("media_too_large");
  });

  test("a request that never reached the server counts as offline", () => {
    expect(requestError({ isAxiosError: true, message: "Network Error" }).code).toBe("offline");
    expect(errorText("offline", t)).toBe(t("kh.drafts.error.offline"));
  });
});

describe("useKhPolling", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  test("looks again every 3 seconds while needed and stops when the page is left", async () => {
    vi.useFakeTimers();
    const load = vi.fn(async () => true);
    const page = mountPage(load);
    await vi.advanceTimersByTimeAsync(0);
    expect(load).toHaveBeenCalledTimes(1);
    await vi.advanceTimersByTimeAsync(3000);
    expect(load).toHaveBeenCalledTimes(2);

    page.unmount();
    await vi.advanceTimersByTimeAsync(9000);
    expect(load).toHaveBeenCalledTimes(2);
  });

  test("stops once nothing is being recognized", async () => {
    vi.useFakeTimers();
    const load = vi.fn(async () => false);
    mountPage(load);
    await vi.advanceTimersByTimeAsync(9000);
    expect(load).toHaveBeenCalledTimes(1);
  });
});
