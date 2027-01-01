// KH: which one dialog the start page opens for a signed-in person (D59, D68, D69): the tour for a new person (or for
// everybody after a version that brings it, D109), then the question about what the person does not tolerate, the news
// (never right after the tour, D121), then the new-address card (D85), then the question about setting this device up.
// Never more than one, so they do not pile up.
import type { KhOnboardingStatus } from "./api/onboarding";
import { shouldShowTour } from "./tour";

export type KhStartDialog = "tour" | "intolerances" | "news" | "address" | "device" | null;

export interface KhStartFacts {
  status: KhOnboardingStatus | null;
  signedIn: boolean;
  /** The add-on "Allergene" is on, so "Verträgst du etwas nicht?" makes sense. */
  allergensOn: boolean;
  /** There are news the person has not seen. */
  hasNews: boolean;
  /** The unseen news bring the tour (D109): shown like the tour of a new person, instead of the cards. */
  newTour: boolean;
  /** The address changed and this person has not seen the card yet (see addressCardDue). */
  addressChanged: boolean;
  /** This device should be asked about its setup (see shouldAskDevice). */
  askDevice: boolean;
  /** Dialogs already answered on this page: skipped, so the next one follows at once instead of on the next load. */
  done?: KhStartDialog[];
}

/** The dialog to open. Without a status, or while a first step (own password, e-mail address) is open, none. */
export function startDialog(facts: KhStartFacts): KhStartDialog {
  const { status, signedIn } = facts;
  if (!signedIn || !status || status.mustChangePassword || status.needsEmail) return null;
  const open = (dialog: KhStartDialog) => !facts.done?.includes(dialog);
  if (open("tour") && (facts.newTour || shouldShowTour(status, signedIn))) return "tour";
  if (open("intolerances") && facts.allergensOn && !status.intolerancesAsked) return "intolerances";
  if (open("news") && open("tour") && facts.hasNews) return "news"; // the tour shows the app as it is today
  if (open("address") && facts.addressChanged) return "address";
  return open("device") && facts.askDevice ? "device" : null;
}
