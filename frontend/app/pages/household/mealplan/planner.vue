<template>
  <v-container>
    <RecipeDialogAddToShoppingList
      v-if="shoppingLists"
      v-model="shoppingListDialog"
      :recipes="weekRecipesWithScales"
      :shopping-lists="shoppingLists"
      @list-created="addShoppingList"
    />
    <GroupMealPlanCalendarDialog v-model="calendarDialog" />
    <!-- KH: "Woche vorschlagen" (D70) -->
    <KhWeekSuggestion v-model="suggestionDialog" :days="days" :meals="allMeals" @planned="onSuggestionPlanned" />
    <!-- range navigation and page actions share one toolbar, kept apart from the plan below -->
    <div class="d-flex flex-wrap align-center ga-2">
      <div class="range-nav d-flex align-center ga-2">
        <!-- KH: icon buttons have a name for screen readers (aria-label) -->
        <v-btn
          :icon="$globals.icons.chevronLeft"
          flat
          rounded="md"
          density="comfortable"
          :aria-label="$t('kh.labels.previous-week')"
          @click="() => changeWeek(-1)"
        />
        <v-menu
          v-model="state.picker"
          :close-on-content-click="false"
          transition="scale-transition"
          offset-y
          min-width="auto"
        >
          <template #activator="{ props }">
            <v-btn
              class="range-button"
              color="primary"
              v-bind="props"
            >
              <v-icon start>
                {{ $globals.icons.calendar }}
              </v-icon>
              {{ $d(visibleRange.start, "short") }} - {{ $d(visibleRange.end, "short") }}
            </v-btn>
          </template>

          <v-card>
            <MealPlanDatePicker
              v-model="state.range"
              hide-header
              :multiple="'range'"
              :first-day-of-week="firstDayOfWeek"
              :local="$i18n.locale"
            />

            <template v-if="isDaysMode">
              <v-card-text>
                <v-number-input
                  v-model="numberOfDaysPast"
                  :min="0"
                  inset
                  :label="$t('meal-plan.numberOfDaysPast-label')"
                  :hint="$t('meal-plan.numberOfDaysPast-hint')"
                  persistent-hint
                />
              </v-card-text>

              <v-card-text>
                <v-number-input
                  v-model="numberOfDays"
                  :min="1"
                  inset
                  :label="$t('meal-plan.numberOfDays-label')"
                  :hint="$t('meal-plan.numberOfDays-hint')"
                  persistent-hint
                />
              </v-card-text>
            </template>
            <template v-else>
              <v-card-text>
                <v-number-input
                  v-model="numberOfWeeksPast"
                  :min="0"
                  inset
                  :label="$t('meal-plan.numberOfWeeksPast-label')"
                  :hint="$t('meal-plan.numberOfWeeksPast-hint')"
                  persistent-hint
                />
              </v-card-text>

              <v-card-text>
                <v-number-input
                  v-model="numberOfWeeks"
                  :min="1"
                  inset
                  :label="$t('meal-plan.numberOfWeeks-label')"
                  :hint="$t('meal-plan.numberOfWeeks-hint')"
                  persistent-hint
                />
              </v-card-text>
            </template>
          </v-card>
        </v-menu>
        <v-btn
          :icon="$globals.icons.chevronRight"
          flat
          rounded="md"
          density="comfortable"
          :aria-label="$t('kh.labels.next-week')"
          @click="() => changeWeek(1)"
        />
      </div>
      <!-- KH: Mealie's switch is English only; Kochheft shows weeks (D76) -->
      <v-btn-toggle
        v-if="!khOn.planner"
        v-model="mealPlanPreferences.mode"
        mandatory
        divided
        variant="outlined"
        color="primary"
        density="comfortable"
      >
        <v-btn value="weeks">
          <v-badge
            :model-value="hiddenWeekMealCount > 0"
            :content="hiddenWeekMealCount"
            color="primary"
            inline
          >
            <span :class="{ 'me-1': hiddenWeekMealCount > 0 }">{{ $t("meal-plan.weeks") }}</span>
          </v-badge>
          <v-tooltip v-if="hiddenWeekMealCount > 0" activator="parent" location="bottom">
            {{ $t("meal-plan.week-meals-hidden", hiddenWeekMealCount) }}
          </v-tooltip>
        </v-btn>
        <v-btn value="days">
          {{ $t("meal-plan.days") }}
        </v-btn>
      </v-btn-toggle>
      <!-- KH: D70 -->
      <v-btn
        v-if="khOn.planner"
        variant="outlined"
        color="primary"
        :prepend-icon="$globals.icons.calendar"
        @click="suggestionDialog = true"
      >
        {{ $t("kh.week-suggestion.button") }}
      </v-btn>
      <!-- KH: the shopping list for the whole range as a button of its own, not under the three dots (D76) -->
      <v-btn
        v-if="khOn.shopping"
        variant="outlined"
        color="primary"
        :prepend-icon="$globals.icons.cartCheck"
        :disabled="!hasRecipes"
        @click="addAllToList"
      >
        {{ $t("kh.planner.all-to-list") }}
      </v-btn>
      <!-- KH: D73 -->
      <v-btn variant="outlined" :prepend-icon="$globals.icons.shareVariant" @click="shareWeek(mealsByDate)">
        {{ $t("kh.week-share.button") }}
      </v-btn>
      <BaseButtonGroup
        class="d-flex ms-auto"
        :buttons="[
          edit ? {
            icon: $globals.icons.calendar,
            text: $t('general.view'),
            event: 'view',
          } : {
            icon: $globals.icons.edit,
            text: $t('general.edit'),
            event: 'edit',
          },
          {
            icon: $globals.icons.dotsVertical,
            text: '',
            event: 'three-dot',
            children: [
              {
                icon: $globals.icons.calendar,
                text: $t('meal-plan.calendar-feed'),
                event: 'calendar-feed',
              },
              {
                icon: $globals.icons.cog,
                text: $t('general.settings'),
                event: 'settings',
              },
            ],
          },
        ]"
        @edit="router.push({ name: TABS.edit, query: route.query })"
        @view="router.push({ name: TABS.view, query: route.query })"
        @settings="router.push('/household/mealplan/settings')"
        @calendar-feed="calendarDialog = true"
      />
    </div>
    <v-divider class="my-4" />
    <div>
      <!-- KH: D72: the wishes sit beside the plan on wide screens and above it on small ones -->
      <div class="d-md-flex ga-4">
        <KhWishes v-if="khOn.planner" ref="wishesPanel" :days="days" class="order-md-2 mb-4 mb-md-0" @planned="actions.refreshAll()" />
        <div class="flex-grow-1" style="min-width: 0">
          <NuxtPage
            :mealplans="plans"
            :actions="actions"
          />
        </div>
      </div>
    </div>

    <v-row />
  </v-container>
</template>

<script setup lang="ts">
import { addDays, addWeeks, differenceInCalendarDays, format, isSameDay, isValid, parseISO } from "date-fns";
import GroupMealPlanCalendarDialog from "~/components/Domain/Household/GroupMealPlanCalendarDialog.vue";
import RecipeDialogAddToShoppingList from "~/components/Domain/Recipe/RecipeDialogAddToShoppingList.vue";
import { useAddToShoppingListDialog } from "~/composables/shopping-list-page/use-add-to-shopping-list-dialog";
import type { MealsByDate } from "~/composables/use-group-mealplan";
import { getScaledRecipes, getWeekRange, useMealplans } from "~/composables/use-group-mealplan";
import { onKhReconnect } from "~~/kh/app/composables/use-kh-connection"; // KH: D63
import { useHouseholdSelf } from "~/composables/use-households";
import { useKhOn } from "~~/kh/app/composables/use-kh-addons"; // KH: add-on switches (D46)
import KhWeekSuggestion from "~~/kh/app/components/KhWeekSuggestion.vue"; // KH: D70
import KhWishes from "~~/kh/app/components/KhWishes.vue"; // KH: D72
import { firstDayOfWeek as khFirstDayOfWeek } from "~~/kh/app/lib/week-start"; // KH: D76
import { shareWeek } from "~~/kh/app/composables/use-kh-share-week"; // KH: D73
import { alert } from "~/composables/use-toast"; // KH: D70
import { useUserMealPlanPreferences } from "~/composables/use-users/preferences";

definePageMeta({
  middleware: ["auth"],
});

const TABS = {
  view: "household-mealplan-planner-view",
  edit: "household-mealplan-planner-edit",
};

const route = useRoute();
const router = useRouter();
const i18n = useI18n();
const { household, actions: householdActions } = useHouseholdSelf();
const { shoppingLists, open: shoppingListDialog, addAllToList, addShoppingList } = useAddToShoppingListDialog();
const khOn = useKhOn(); // KH: D46
const calendarDialog = ref(false);
const suggestionDialog = ref(false); // KH: D70
const wishesPanel = ref<InstanceType<typeof KhWishes>>(); // KH: D72

useSeoMeta({
  title: i18n.t("kh.nav.mealplan"), // KH: the same name as the menu entry (D76)
});

// useHouseholdSelf() caches data in a module-level singleton for the lifetime of the tab,
// so revisiting this page via client-side navigation can otherwise use a stale
// firstDayOfWeek value if household preferences were changed elsewhere (e.g. Admin
// Households panel) in the same session. Force a revalidation whenever this page is entered.
onMounted(() => {
  householdActions.refresh();
});

const mealPlanPreferences = useUserMealPlanPreferences();
// KH: the Weeks/Days switch is hidden, so a device that stored "days" would be stuck in it (D76)
watchEffect(() => {
  if (khOn.value.planner) mealPlanPreferences.value.mode = "weeks";
});
const isDaysMode = computed(() => mealPlanPreferences.value.mode === "days");
const numberOfDaysPast = ref<number>(mealPlanPreferences.value.numberOfDaysPast || 0);
const numberOfDays = ref<number>(mealPlanPreferences.value.numberOfDays || 7);
watch(numberOfDaysPast, (val) => {
  mealPlanPreferences.value.numberOfDaysPast = Number(val);
});
watch(numberOfDays, (val) => {
  mealPlanPreferences.value.numberOfDays = Number(val);
});
const numberOfWeeksPast = ref<number>(mealPlanPreferences.value.numberOfWeeksPast || 0);
const numberOfWeeks = ref<number>(mealPlanPreferences.value.numberOfWeeks || 1);
watch(numberOfWeeksPast, (val) => {
  mealPlanPreferences.value.numberOfWeeksPast = Number(val);
});
watch(numberOfWeeks, (val) => {
  mealPlanPreferences.value.numberOfWeeks = Number(val);
});

// Force to /view if current route is /planner
if (route.path === "/household/mealplan/planner") {
  router.push({
    name: TABS.view,
    query: route.query,
  });
}

const edit = computed(() => {
  return route.path.startsWith("/household/mealplan/planner/edit");
});

function safeParseISO(date: string, fallback: Date | undefined = undefined) {
  try {
    const parsed = parseISO(date);
    return isValid(parsed) ? parsed : fallback;
  }
  catch {
    return fallback;
  }
}

// In weeks mode these are a day in the first and last week of the default range; `visibleRange` rounds them out to whole weeks
function defaultStartDate() {
  return isDaysMode.value
    ? addDays(new Date(), -numberOfDaysPast.value)
    : addWeeks(new Date(), -numberOfWeeksPast.value);
}

function defaultEndDate() {
  return isDaysMode.value
    ? addDays(new Date(), numberOfDays.value - 1)
    : addWeeks(new Date(), numberOfWeeks.value - 1);
}

// Initialize dates from query parameters or defaults
const initialStartDate = safeParseISO(route.query.start as string, defaultStartDate());
const initialEndDate = safeParseISO(route.query.end as string, defaultEndDate());

const state = ref({
  range: [initialStartDate, initialEndDate] as [Date, Date],
  start: initialStartDate,
  picker: false,
  end: initialEndDate,
});

const firstDayOfWeek = computed(() => {
  return khFirstDayOfWeek(household.value?.preferences?.firstDayOfWeek, i18n.locale.value); // KH: D76
});

function changeWeek(step: number) {
  const { start, end } = visibleRange.value;
  const stepSize = differenceInCalendarDays(end, start) + 1;
  state.value.range = [
    addDays(start, step * stepSize),
    addDays(end, step * stepSize),
  ];
}

watch(isDaysMode, () => {
  state.value.range = [defaultStartDate(), defaultEndDate()];
});

// In weeks mode the planner shows whole weeks, so the selected range is rounded out to the weeks it touches
const visibleRange = computed(() => {
  const sorted = [...state.value.range].sort((a, b) => a.getTime() - b.getTime());

  const start = sorted[0] ?? defaultStartDate();
  const end = sorted[sorted.length - 1] ?? defaultEndDate();

  if (isDaysMode.value) {
    return { start, end };
  }

  return {
    start: getWeekRange(start, firstDayOfWeek.value).start,
    end: getWeekRange(end, firstDayOfWeek.value).end,
  };
});

// Once a range is fully picked, show the whole weeks in the picker too. A half-picked range (one date)
// is left alone, so the picker can still take the second click.
watch(visibleRange, ({ start, end }) => {
  if (isDaysMode.value) return;

  const [first, last] = state.value.range;
  if (state.value.range.length === 2 && !(first && last && isSameDay(first, start) && isSameDay(last, end))) {
    state.value.range = [start, end];
  }
});

// Update query parameters when date range changes
watch(visibleRange, (newRange) => {
  // Keep current route name and params, just update the query
  router.replace({
    name: route.name || TABS.view,
    params: route.params,
    query: {
      ...route.query,
      start: format(newRange.start, "yyyy-MM-dd"),
      end: format(newRange.end, "yyyy-MM-dd"),
    },
  });
}, { immediate: true });

const { mealplans, actions } = useMealplans(visibleRange);
onKhReconnect(() => void actions.refreshAll()); // KH: the server is back, load the week again (D63)

function filterMealByDate(date: Date) {
  if (!mealplans.value) return [];
  return mealplans.value.filter((meal) => {
    // week entries aren't planned for a specific day
    if (meal.endDate) return false;

    const mealDate = parseISO(meal.date);
    return isSameDay(mealDate, date);
  });
}

const days = computed(() => {
  const numDays
    = Math.floor((visibleRange.value.end.getTime() - visibleRange.value.start.getTime()) / (1000 * 60 * 60 * 24)) + 1;

  // Calculate absolute value
  if (numDays < 0) return [];

  return Array.from(Array(numDays).keys()).map(
    (i) => {
      const date = new Date(visibleRange.value.start.getTime());
      date.setDate(date.getDate() + i);
      return date;
    },
  );
});

const mealsByDate = computed(() => {
  return days.value.map((day) => {
    return { date: day, meals: filterMealByDate(day) };
  });
});

/**
 * The visible days grouped by week, each with that week's entries, so meals can be planned for any visible week.
 * Week entries are grouped by their own dates rather than the current weeks, so they still show up (as a week
 * without days) if the household's first day of the week has changed since they were planned.
 */
const mealsByWeek = computed(() => {
  const weeks = new Map<string, { week: MealsByDate; days: MealsByDate[] }>();
  const getWeek = (start: Date, end: Date) => {
    const key = format(start, "yyyy-MM-dd");
    if (!weeks.has(key)) {
      weeks.set(key, { week: { date: start, endDate: end, meals: [] }, days: [] });
    }
    return weeks.get(key)!;
  };

  for (const day of mealsByDate.value) {
    const { start, end } = getWeekRange(day.date, firstDayOfWeek.value);
    getWeek(start, end).days.push(day);
  }

  for (const meal of mealplans.value ?? []) {
    if (meal.endDate) {
      getWeek(parseISO(meal.date), parseISO(meal.endDate)).week.meals.push(meal);
    }
  }

  return [...weeks.values()].sort((a, b) => a.week.date.getTime() - b.week.date.getTime());
});

/** Each week followed by its days, the order the planner pages lay them out in. Days mode leaves out the weeks. */
const plans = computed(() => isDaysMode.value
  ? mealsByDate.value
  : mealsByWeek.value.flatMap(({ week, days }) => [week, ...days]));

const hiddenWeekMealCount = computed(() => isDaysMode.value
  ? (mealplans.value ?? []).filter(meal => meal.endDate).length
  : 0);

const allMeals = computed(() => plans.value.flatMap(({ meals }) => meals));

const hasRecipes = computed(() => {
  return allMeals.value.some(meal => meal.recipe);
});

// KH: D70: after "Woche vorschlagen" planned some dinners, reload and offer the shopping list
async function onSuggestionPlanned(count: number) {
  await actions.refreshAll();
  void wishesPanel.value?.reload(); // KH: D72: planning a wished recipe ended its wish
  alert.success(i18n.t("kh.week-suggestion.planned", count), null, {
    timeout: 10000,
    action: khOn.value.shopping ? { onClick: addAllToList, message: i18n.t("kh.week-suggestion.to-list") } : undefined,
  });
}

const weekRecipesWithScales = computed(() => {
  return getScaledRecipes(allMeals.value);
});
</script>

<style scoped>
/* the arrows stay beside the range on narrow screens, and a long range wraps inside its button instead */
.range-nav {
  min-width: 0;
}

.range-button {
  flex-shrink: 1;
  min-width: 0;
  height: auto;
  min-height: var(--v-btn-height);
  padding-block: 0.25em;
}

.range-button :deep(.v-btn__content) {
  white-space: normal;
}
</style>
