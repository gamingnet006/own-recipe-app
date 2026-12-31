// KH: the API of a person's own side menu (D58) and bar at the bottom (D116) as a Mealie API class; the types are written by hand
// (mealie/kh/navigation).
import { BaseAPI } from "~/lib/api/base/base-clients";
import type { KhAccent } from "../accent-colours";
import type { KhLocale } from "../locale";
import type { KhUnitStyle } from "../unit-style";

export interface KhNavigationSettings {
  /** Keys of the side-menu entries the person hid. */
  hidden: string[];
  /** Whether the simple view (D79) is on. */
  simple: boolean;
  /** The language the person chose; null: they never did, the device decides. */
  locale: KhLocale | null;
  /** The own accent colour; null: the installation's. */
  accent: KhAccent | null;
  /** How units show in recipes; null: as stored per unit. */
  units: KhUnitStyle | null;
  /** What stands in the bar at the bottom before More, in this order; null: the usual entries. */
  bar: string[] | null;
}

/** The parts a request can change besides the hidden entries; one left out stays as stored. "installation" gives the own
 * colour up, "default" the unit style, an empty list the own bar. */
export interface KhNavigationChange {
  simple?: boolean;
  locale?: KhLocale;
  accent?: KhAccent | "installation";
  units?: KhUnitStyle | "default";
  bar?: string[];
}

export class KhNavigationApi extends BaseAPI {
  /** The own hidden entries. */
  async get() {
    return await this.requests.get<KhNavigationSettings>("/api/kh/navigation");
  }

  /** Stores the own hidden entries and the parts of CHANGE. */
  async put(hidden: string[], change: KhNavigationChange = {}) {
    return await this.requests.put<KhNavigationSettings, KhNavigationChange & { hidden: string[] }>("/api/kh/navigation", { hidden, ...change });
  }

  /** The admin reads a person's simple view switch. */
  async getSimple(userId: string) {
    return await this.requests.get<{ simple: boolean }>(`/api/kh/admin/navigation/${userId}`);
  }

  /** The admin switches a person's simple view. */
  async putSimple(userId: string, simple: boolean) {
    return await this.requests.put<{ simple: boolean }, { simple: boolean }>(`/api/kh/admin/navigation/${userId}`, { simple });
  }
}
