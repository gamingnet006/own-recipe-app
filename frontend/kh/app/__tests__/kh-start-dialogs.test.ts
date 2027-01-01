// KH: tests for what the start page opens by itself after an update (D121): cards for fresh news, one summary after a long
// break, and never news on top of the introduction. Also the window that lists them (KhNewsList).
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import BaseDialog from "~/components/global/BaseDialog.vue";
import BaseDialogContent from "~/components/global/BaseDialogContent.vue";
import KhCards from "../components/KhCards.vue";
import KhNews from "../components/KhNews.vue";
import KhNewsList from "../components/KhNewsList.vue";
import KhStartDialogs from "../components/KhStartDialogs.vue";
import KhTour from "../components/KhTour.vue";
import { khAddons } from "../composables/use-kh-addons";
import { khOnboarding } from "../composables/use-kh-onboarding";
import { forAddons, newsTextKey, WHATS_NEW } from "../lib/whats-new";
import { i18n } from "~/tests/setup";
import en from "../../lang/en-US.json";

const postMock = vi.hoisted(() => vi.fn());
vi.mock("~/composables/api/api-client", () => ({ useRequests: () => ({ post: postMock }) }));
vi.mock("vuetify", async original => ({ ...await original<object>(), useDisplay: () => ({ xs: ref(true) }) }));
i18n.global.mergeLocaleMessage("en-US", en);

const DAY = 24 * 60 * 60 * 1000;
const newest = WHATS_NEW[0]!;
const released = Date.parse(newest.date);

beforeEach(() => {
  postMock.mockReset().mockResolvedValue({ error: null });
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.stubGlobal("useNuxtApp", () => ({ $globals: { icons: {} }, $khFeatures: { addressChangedAt: null } }));
  vi.stubGlobal("useMealieAuth", () => ({ user: ref({ id: "u1", groupSlug: "home", admin: false }) }));
  vi.stubGlobal("useRoute", () => ({ params: {} }));
  vi.stubGlobal("navigateTo", vi.fn());
});
afterEach(() => {
  vi.useRealTimers();
});

const global = {
  components: { BaseDialog, BaseDialogContent, KhCards, KhNews, KhNewsList, KhTour },
  mocks: { $globals: { icons: {} }, $vuetify: { display: { xs: true } } },
  stubs: {
    KhIntolerancesDialog: true,
    VDialog: { props: ["modelValue"], template: "<div v-if='modelValue'><slot /></div>" },
    VBtn: { template: "<button type='button'><slot /></button>" },
  },
};

/** The start page's dialogs for a person who last saw NEWS_SEEN, DAYS after the newest release. */
function start(newsSeen: string | null, days: number, tour = false) {
  vi.setSystemTime(released + days * DAY);
  khOnboarding.status = { mustChangePassword: false, needsEmail: false, pendingEmail: null, tour, newsSeen, intolerancesAsked: true };
  return mount(KhStartDialogs, { global });
}
type Page = ReturnType<typeof start>;
const press = (page: Page, label: string) => page.findAll("button").find(button => button.text() === label)!.trigger("click");
const lines = (page: Page) => page.findAll("v-expansion-panel-title").map(line => line.text());
const sent = () => postMock.mock.calls.map(([address, body]) => [address, body]);
const title = (version: string, card: { icon: string; key: string }) => i18n.global.t(`${newsTextKey(version, card)}.title`);

describe("after an update", () => {
  test("fresh news come as cards, of the two newest versions at most", async () => {
    const page = start(WHATS_NEW[3]!.version, 1); // three versions are new, the oldest a few days old
    expect(page.findComponent(KhNewsList).exists()).toBe(false);
    expect(page.find("h2").text()).toBe(title(newest.version, newest.cards[0]!));
    const shown = page.findComponent(KhNews).findComponent(KhCards).props("cards") as { title: string }[];
    const two = [newest, WHATS_NEW[1]!];
    expect(shown.map(card => card.title)).toEqual(two.flatMap(({ version, cards }) => cards.map(card => title(version, card))));
  });

  test("after more than 30 days one page sums them up, and closing it counts them as seen", async () => {
    const page = start("1.14", 60);
    expect(page.findComponent(KhNews).exists()).toBe(false);
    expect(lines(page)).toHaveLength(6);
    expect(lines(page)[0]).toBe(title(newest.version, newest.cards[0]!));
    await press(page, en.kh.news.done);
    await flushPromises();
    expect(lines(page)).toEqual([]);
    expect(sent()).toEqual([["/api/kh/onboarding/news-seen", { version: newest.version }]]);
  });
});

test("whoever gets the introduction gets no news after it: it counts them as seen", async () => {
  const page = start(WHATS_NEW[1]!.version, 1, true);
  await press(page, en.kh.tour.skip);
  await flushPromises();
  expect(page.find("h2").exists()).toBe(false);
  expect(sent()).toContainEqual(["/api/kh/onboarding/tour-done", {}]);
  expect(sent()).toContainEqual(["/api/kh/onboarding/news-seen", { version: newest.version }]);
});

test("the list under More holds every version with its day, nothing to click through", () => {
  const page = mount(KhNewsList, { props: { modelValue: true }, global });
  const shown = forAddons(WHATS_NEW, khAddons.enabled);
  expect(page.findAll("h3").map(heading => heading.text().split(",")[0])).toEqual(shown.map(({ version }) => `Version ${version}`));
  expect(lines(page)).toEqual(shown.flatMap(({ version, cards }) => cards.map(card => title(version, card))));
});
