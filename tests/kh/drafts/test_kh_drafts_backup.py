"""KH: tests that drafts survive a backup and its restore (phase 2): their JSON columns come back as they were
saved, approved_at as a date, and the originals with them. Mealie's own tables have no JSON column, so its
restore never had to handle one."""

import copy
import re
import shutil
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import sqlalchemy as sa
from fastapi.testclient import TestClient

from mealie.core.config import get_app_settings
from mealie.db.db_setup import session_context
from mealie.db.models._model_base import SqlAlchemyBase
from mealie.db.models.users.users import User
from mealie.kh.addons.models import KhHouseholdAddons
from mealie.kh.drafts.files import drafts_root
from mealie.services.backups_v2 import alchemy_exporter
from mealie.services.backups_v2.alchemy_exporter import AlchemyExporter
from mealie.services.backups_v2.backup_v2 import BackupV2
from tests.kh.drafts.helpers import DRAFTS, get_draft, png, post_draft
from tests.utils.fixture_schemas import TestUser

TEXT = "Testkuchen: 200 g Mehl, 100 g Zucker, 3 Eier, 1 Prise Salz. 30 Minuten backen."


def test_restore_keeps_json_columns_as_saved():
    row = {
        "id": str(uuid4()),
        "original_files": ["original-1.webp"],
        "recipe": {"id": str(uuid4()), "name": "Testkuchen", "recipeIngredient": [{"note": "200 g Mehl"}]},
        "warnings": [{"kind": "similar_title", "name": "Testkuchen", "recipeSlug": None, "draftId": str(uuid4())}],
        "approved_at": "2026-10-31T12:00:00",
    }
    exporter = AlchemyExporter(get_app_settings().DB_URL)
    restored = exporter.convert_types({"kh_drafts": [copy.deepcopy(row)]})["kh_drafts"][0]
    exporter.engine.dispose()

    for column in ("original_files", "recipe", "warnings"):
        assert restored[column] == row[column]
    assert restored["approved_at"] == datetime.fromisoformat(row["approved_at"])


def test_every_json_column_is_restored_as_saved():
    """Like Mealie's guard for datetime columns: a JSON column missing from look_for_json breaks restores."""
    json_columns = {
        column.name
        for table in SqlAlchemyBase.metadata.tables.values()
        for column in table.columns
        if isinstance(column.type, sa.JSON)
    }
    assert json_columns <= AlchemyExporter.look_for_json


def test_drafts_survive_backup_and_restore(api_client: TestClient, unique_user: TestUser, fake_ai):
    fake_ai("recipe.json")
    photo = post_draft(api_client, unique_user, files={"images": ("zettel.png", png(400, 300), "image/png")})
    text = post_draft(api_client, unique_user, data={"text": TEXT})
    saved = post_draft(api_client, unique_user, data={"text": TEXT})
    drafts = [response.json()["id"] for response in (photo, text, saved)]
    approved = api_client.post(f"{DRAFTS}/{drafts[2]}/approve", json={"force": True}, headers=unique_user.token)
    assert approved.status_code == 200
    before = [get_draft(api_client, unique_user, draft).json() for draft in drafts]
    assert before[0]["originalFiles"] and before[1]["warnings"] and before[2]["approvedAt"]  # every column is filled

    backup_v2 = BackupV2(get_app_settings().DB_URL)
    backup = backup_v2.backup()
    shutil.rmtree(drafts_root().parent)  # like a new install, which has no kh folder before its first photo
    backup_v2.restore(backup)
    backup_v2.db_exporter.engine.dispose()

    assert [get_draft(api_client, unique_user, draft).json() for draft in drafts] == before
    assert api_client.get(f"{DRAFTS}/{drafts[0]}/originals/1", headers=unique_user.token).status_code == 200


def test_restore_copes_with_a_table_of_leftovers_only(unique_user: TestUser):
    """A deleted household leaves its add-on row behind, because SQLite in Mealie checks no foreign keys. Where such
    rows were all a table held, the restore inserted a blank row instead, failed and left an empty database."""
    exporter = AlchemyExporter(get_app_settings().DB_URL)
    dump = exporter.dump()
    people = len(dump["users"])
    dump["kh_household_addons"] = [{"id": str(uuid4()), "household_id": str(uuid4()), "flags": {}}]

    exporter.drop_all()
    exporter.restore(dump)

    with session_context() as session:
        assert session.scalar(sa.select(sa.func.count()).select_from(KhHouseholdAddons)) == 0
        assert session.scalar(sa.select(sa.func.count()).select_from(User)) == people > 0


def test_restore_builds_every_branch_the_backup_was_on(monkeypatch):
    """Once Mealie adds a migration beside the kh branch, a backup records two heads; both must be built."""
    upgrades: list[str] = []
    monkeypatch.setattr(alchemy_exporter.command, "upgrade", lambda config, revision: upgrades.append(revision))
    exporter = AlchemyExporter(get_app_settings().DB_URL)
    exporter.restore({"alembic_version": [{"version_num": "mealie_head"}, {"version_num": "kh0001"}]})
    exporter.engine.dispose()
    assert upgrades == ["mealie_head", "kh0001"]


def test_every_serial_id_is_reset_after_a_postgres_restore():
    """Mealie resets Postgres id counters after a restore from a fixed list; a table missing there hands out ids
    that already exist (seen with recipe_note_ref_link). Like the datetime guard, this keeps the list complete."""
    serial = set()
    for table in SqlAlchemyBase.metadata.tables.values():
        keys = list(table.primary_key.columns)
        if len(keys) == 1 and isinstance(keys[0].type, sa.Integer) and keys[0].autoincrement in (True, "auto"):
            serial.add(table.name)
    reset = set(re.findall(r'\("\w+_id_seq", "(\w+)"\)', Path(alchemy_exporter.__file__).read_text()))
    assert serial <= reset, f"missing from the sequence reset in AlchemyExporter.restore: {sorted(serial - reset)}"
