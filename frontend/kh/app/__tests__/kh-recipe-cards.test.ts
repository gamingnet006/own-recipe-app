// KH: what Kochheft adds to Mealie's two recipe cards: every tag instead of the first two, and who added the recipe behind
// its name, only for the own group.
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, test, vi } from "vitest";
import { ref } from "vue";
import RecipeCard from "~/components/Domain/Recipe/RecipeCard.vue";
import RecipeCardMobile from "~/components/Domain/Recipe/RecipeCardMobile.vue";

const ownGroup = vi.hoisted(() => ({ value: true }));
vi.mock("~/composables/use-logged-in-state", () => ({ useLoggedInState: () => ({ isOwnGroup: ref(ownGroup.value) }) }));

const passthrough = { template: "<div><slot /></div>" };
const stubs = {
  VCard: passthrough, VCardTitle: passthrough, VCardActions: passthrough, VListItem: passthrough, VImg: passthrough,
  VListItemTitle: passthrough, VListItemSubtitle: passthrough, VExpandTransition: passthrough,
  VHover: { template: "<div><slot :props=\"{}\" /></div>" },
  VChip: { template: "<button class=\"tag\"><slot /></button>" },
  RecipeCardImage: true, RecipeFavoriteBadge: true, RecipeContextMenu: true, SafeMarkdown: true, KhAllergenMark: true,
  KhAddedBy: { props: ["recipeId"], template: "<i>{{ `(${recipeId})` }}</i>" },
};
const tags = ["Dessert", "Französisch", "Ofen", "Ostern"].map(name => ({ id: name, name, slug: name.toLowerCase() }));

beforeEach(() => {
  ownGroup.value = true;
  vi.stubGlobal("useMealieAuth", () => ({ user: ref({ groupSlug: "familie" }) }));
  vi.stubGlobal("useRoute", () => ({ params: { groupSlug: "familie" } }));
});

describe.each([["large", RecipeCard], ["small", RecipeCardMobile]])("the %s recipe card", (_, card) => {
  const render = () => mount(card as typeof RecipeCardMobile, {
    props: { name: "Vanillecreme", slug: "vanillecreme", description: "", recipeId: "Anna", tags },
    global: { stubs, mocks: { $globals: { icons: {} } } },
  });

  test("shows every tag", () => {
    expect(render().findAll(".tag").map(tag => tag.text())).toEqual(["Dessert", "Französisch", "Ofen", "Ostern"]);
  });

  test("names who added the recipe behind its name", () => {
    expect(render().text().replace(/\s+/g, " ")).toContain("Vanillecreme (Anna)");
  });

  test("names nobody to other groups", () => {
    ownGroup.value = false;
    expect(render().text()).not.toContain("(Anna)");
  });
});
