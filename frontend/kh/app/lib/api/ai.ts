// KH: the AI list's API (D39) as a Mealie API class: the providers' order and state for managers, and whether any
// AI is available for everyone. The types are written by hand like the drafts' (mealie/kh/ai/schemas.py).
import { BaseAPI } from "~/lib/api/base/base-clients";
import { OWN_ERRORS } from "./own-errors";

const ai = "/api/kh/ai";

/** A provider with its place in the list and its state: ready, quota, key, model or unreachable. */
export interface KhProviderState {
  providerId: string;
  name: string;
  model: string;
  position: number;
  status: string;
  pausedUntil: string | null;
  supportsImages: boolean | null;
  baseUrl: string | null; // the address only, never the key
}

export interface KhAiStatus {
  available: boolean; // any provider can take a request now
  configured: boolean; // the group has a provider at all
}

export class KhAiApi extends BaseAPI {
  /** The group's providers in the list's order. */
  async providers() {
    return await this.requests.get<KhProviderState[]>(`${ai}/providers`);
  }

  /** Sets the order; IDS names every provider of the group exactly once. */
  async setOrder(ids: string[]) {
    return await this.requests.put<KhProviderState[], { providerIds: string[] }>(`${ai}/providers/order`, {
      providerIds: ids,
    });
  }

  /** Whether any provider can take a request now. */
  async status() {
    return await this.requests.get<KhAiStatus>(`${ai}/status`);
  }

  /** The models a local AI at BASE_URL offers (D107); fails (502) when no AI answers there. */
  async localModels(baseUrl: string) {
    // The setup section shows its own text when no AI answers
    return await this.requests.post<{ models: string[] }, { baseUrl: string }>(
      `${ai}/local-models`,
      { baseUrl },
      OWN_ERRORS,
    );
  }
}
