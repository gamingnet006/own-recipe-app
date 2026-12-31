// KH: the drafts API (phase 2) as a Mealie API class. The answer types are written by hand, because
// Mealie's type generator only reads mealie/schema and ours live in mealie/kh/drafts/schemas.py.
import type { KhTagRef } from "./tags";
import { BaseAPI } from "~/lib/api/base/base-clients";
import { OWN_ERRORS } from "./own-errors";
import type { RecipeOut } from "~/lib/api/types/recipe";
import { forApproval } from "../draft-edit";
import type { KhDraftEdit } from "../draft-edit";

const drafts = "/api/kh/drafts";

export type KhDraftStatus = "working" | "waiting" | "ready" | "failed" | "approved";
export type KhDraftSource = "link" | "text" | "image";

export interface KhDraftWarning {
  kind:
    | "duplicate_link"
    | "similar_title"
    | "similar_ingredients"
    // what looks wrong in the draft (D39); name is the line, time, temperature, ingredient or units
    | "amount_unparsed"
    | "amount_unusual"
    | "time_unusual"
    | "temperature_unusual"
    | "ingredient_unused"
    | "units_converted"
    | "no_steps"
    | "servings_guessed"
    | "read_without_ai" // D106: a note, the caption reader read it and an AI could read it again
    | "several_dishes" // D110: one dish of a source with several; name is how many
    | "photo_missing"; // a shared note had a photo that did not come along
  name: string;
  recipeSlug: string | null;
  draftId: string | null;
}

export type KhDraftStage = "fetching" | "sound" | "transcribing" | "recipe";

export interface KhDraft {
  id: string;
  groupId: string;
  householdId: string;
  userId: string | null;
  userName: string;
  status: KhDraftStatus;
  retryAt?: string | null; // a waiting draft goes on by itself from then (D98)
  stage?: KhDraftStage | null; // what a working draft does now, for the progress bar
  stageSince?: string | null;
  stageUntil?: string | null; // when the stage probably ends, only where that can be predicted
  sourceType: KhDraftSource;
  sourceNote: string | null; // the file name of a recording (P7.3)
  folder: string | null; // the Notes folder a shared note came from: the review offers it as the category
  sourceUrl: string | null;
  sourceUrlNormalized: string | null;
  sourceText: string | null;
  originalFiles: string[];
  recipe: RecipeOut | null;
  warnings: KhDraftWarning[];
  error: string | null;
  aiModel: string | null;
  aiLocal: boolean | null; // the AI that read it is in the home network; null without AI or for older drafts (D107)
  recipeId: string | null;
  approvedBy: string | null;
  approvedAt: string | null;
  createdAt: string;
  updateAt: string;
}

/** What a file import made (D62): the drafts, and the entries left out with a code (see kh.drafts.skip). */
export interface KhFileImport {
  created: KhDraft[];
  skipped: { name: string; reason: string }[];
}

export interface KhOrigin {
  draftId: string;
  sourceType: KhDraftSource;
  sourceUrl: string | null;
  userName: string;
  createdAt: string;
  aiModel: string | null;
  originalCount: number;
}

/** A category chosen in the review, as the recipe holds it. */
export interface KhCategoryRef {
  id: string;
  name: string;
  slug: string;
}

/** Servings and yield set in the review, the indices of the step links it kept and the categories it chose (D55);
 * saved with the recipe when it is approved. */
export interface KhRecipeChanges {
  recipeServings: number;
  recipeYieldQuantity: number;
  recipeYield: string;
  linkedSteps: number[];
  recipeCategory?: KhCategoryRef[];
  tags: KhTagRef[]; // the tags the review keeps; they start as the recognized ones and are always sent
}

/** The detail of a failed drafts request: a code, and for some codes what goes with it. */
export interface KhRequestError {
  code: string;
  warnings?: KhDraftWarning[]; // 409 duplicates: the hints that are new since the recognition
  slug?: string | null; // 409 already_approved: the saved recipe
}

export class KhDraftsApi extends BaseAPI {
  /** Hands in a link, a text or photos (form fields url, text, images); the recognition runs afterwards. */
  async create(form: FormData) {
    return await this.requests.post<KhDraft, FormData>(drafts, form, OWN_ERRORS);
  }

  /** Hands in a .txt, .md, .pdf or .zip file (D62, D84); PROGRESS gets the share uploaded so far, from 0 to 1. */
  async createFromFile(file: File, progress: (share: number) => void) {
    const form = new FormData();
    form.append("file", file);
    return await this.requests.post<KhFileImport, FormData>(`${drafts}/file`, form, {
      ...OWN_ERRORS,
      onUploadProgress: event => progress(event.total ? event.loaded / event.total : 0),
    });
  }

  /** The household's drafts that are not approved yet, newest first. */
  async list() {
    return await this.requests.get<KhDraft[]>(drafts);
  }

  async get(id: string) {
    return await this.requests.get<KhDraft>(`${drafts}/${id}`);
  }

  /** Changes the name, one ingredient line or one step of a ready draft's recipe; answers the draft as it is now. */
  async edit(id: string, body: KhDraftEdit) {
    return await this.requests.patch<KhDraft, KhDraftEdit>(`${drafts}/${id}/recipe`, body, OWN_ERRORS);
  }

  /** Adds photos to a ready draft, behind the ones it has; without any, the first becomes the cover. */
  async addOriginals(id: string, photos: File[]) {
    const form = new FormData();
    photos.forEach(photo => form.append("images", photo));
    return await this.requests.post<KhDraft, FormData>(`${drafts}/${id}/originals`, form, OWN_ERRORS);
  }

  /** Puts a ready draft's photos in a new order (their current numbers from 1); the first becomes the cover. */
  async reorderOriginals(id: string, order: number[]) {
    return await this.requests.put<KhDraft, { order: number[] }>(`${drafts}/${id}/originals/order`, { order }, OWN_ERRORS);
  }

  /** Starts the recognition of a failed draft again; WITH_AI: of a draft read without AI, by the AI (D106). */
  async retry(id: string, withAi = false) {
    const query = withAi ? "?with_ai=true" : "";
    return await this.requests.post<KhDraft, undefined>(`${drafts}/${id}/retry${query}`, undefined, OWN_ERRORS);
  }

  /** Saves the draft as a recipe with the review's changes; FORCE saves it despite possible duplicates that
   * turned up meanwhile. */
  async approve(id: string, force = false, changes?: KhRecipeChanges) {
    return await this.requests.post<{ slug: string }, { force: boolean } & Partial<KhRecipeChanges>>(
      `${drafts}/${id}/approve`,
      { force, ...(changes && forApproval(changes)) },
      OWN_ERRORS,
    );
  }

  /** Takes an approval back (the recipe was opened for editing and left unsaved): the recipe goes, the draft is ready again. */
  async revert(id: string) {
    return await this.requests.post<KhDraft, undefined>(`${drafts}/${id}/revert`, undefined, OWN_ERRORS);
  }

  async discard(id: string) {
    return await this.requests.delete(`${drafts}/${id}`, OWN_ERRORS);
  }

  /** Where a recipe came from; no data for recipes that were not added through a draft. */
  async origin(recipeId: string) {
    return await this.requests.get<KhOrigin>(`/api/kh/recipes/${recipeId}/origin`);
  }

  /** Address of the n-th original photo (from 1); images send the session cookie, so it works in <img>. */
  originalUrl(id: string, n: number): string {
    return `${drafts}/${id}/originals/${n}`;
  }
}
