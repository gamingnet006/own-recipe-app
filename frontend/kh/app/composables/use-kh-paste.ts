// KH: runs a paste button (intake and review): reads the clipboard and says why nothing came.
import { alert } from "~/composables/use-toast";

/** The paste for a component's buttons: what READ finds on the clipboard, or null with a message: no access (refused, or
 * the iPhone's "Paste" bubble dismissed) or nothing fitting there (MISSING). */
export function useKhPaste() {
  const i18n = useI18n();
  return async function fromClipboard<T>(read: () => Promise<T | null>, missing: string): Promise<T | null> {
    try {
      const found = await read();
      if (found) return found;
      alert.info(i18n.t(missing));
    }
    catch {
      alert.error(i18n.t("kh.drafts.paste-denied"));
    }
    return null;
  };
}
