from .group import *
from .recipe import *
from .server import *
from .users import *

# KH: Kochheft's own tables (phase 2), loaded after Mealie's so Alembic and the ORM know them
# isort: split
from mealie.kh.accounts.models import KhAccountLink  # noqa: F401
from mealie.kh.addons.models import KhHouseholdAddons  # noqa: F401
from mealie.kh.ai.models import KhAiProviderState  # noqa: F401
from mealie.kh.allergens.models import KhRecipeAllergen, KhSubstitution, KhUserAllergies  # noqa: F401
from mealie.kh.amounts.models import KhIngredientExtra, KhStepAmount  # noqa: F401
from mealie.kh.books.models import KhCookbookPrint, KhRecipeFlags  # noqa: F401
from mealie.kh.drafts.models import KhDraft  # noqa: F401
from mealie.kh.duplicates.models import KhDuplicateIgnored  # noqa: F401
from mealie.kh.navigation.models import KhUserNavigation  # noqa: F401
from mealie.kh.notes.models import KhRecipeNote  # noqa: F401
from mealie.kh.notices.models import KhNotice, KhNoticeRead  # noqa: F401
from mealie.kh.notifications.models import KhNotificationSettings, KhPushSubscription  # noqa: F401
from mealie.kh.nutrition.models import KhFoodNutrition  # noqa: F401
from mealie.kh.onboarding.models import KhAccountSettings, KhAccountToken, KhUserOnboarding  # noqa: F401
from mealie.kh.reports.models import KhBugReport  # noqa: F401
from mealie.kh.wishes.models import KhRecipeWish  # noqa: F401
