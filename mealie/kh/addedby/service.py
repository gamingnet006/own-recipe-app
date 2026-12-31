"""KH: who added each recipe of a group, as the short name that stands behind the recipe's name."""

from collections import Counter

import sqlalchemy as sa
from pydantic import UUID4
from sqlalchemy.orm import Session

from mealie.db.models.recipe.recipe import RecipeModel
from mealie.db.models.users.users import User
from mealie.kh.drafts.models import KhDraft


def short_names(session: Session, group_id: UUID4) -> dict[UUID4, str]:
    """The first name of each person of the group; the full name for people who share their first name."""
    people = session.execute(sa.select(User.id, User.full_name, User.username).where(User.group_id == group_id))
    full = {user_id: (name or "").strip() or username or "" for user_id, name, username in people}
    first = {user_id: name.split()[0] for user_id, name in full.items() if name}
    count = Counter(first.values())
    return {user_id: name if count[name] == 1 else full[user_id] for user_id, name in first.items()}


def added_by(session: Session, group_id: UUID4) -> dict[UUID4, str]:
    """The short name of who added each recipe of the group. A recipe belongs to the person who saved it, so who handed
    in its draft comes first; without a draft, or when that account is gone, the owner is named."""
    names = short_names(session, group_id)
    rows = session.execute(
        sa.select(RecipeModel.id, KhDraft.user_id, RecipeModel.user_id)
        .outerjoin(KhDraft, KhDraft.recipe_id == RecipeModel.id)
        .where(RecipeModel.group_id == group_id)
    )
    found = {recipe_id: names.get(submitter) or names.get(owner) for recipe_id, submitter, owner in rows}
    return {recipe_id: name for recipe_id, name in found.items() if name}
