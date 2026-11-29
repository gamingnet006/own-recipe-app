"""KH: tests for reporting problems (D97): anyone reports with text, page and an optional photo; the group's admins
get the bell entry, a push and the list; other groups and non-admins see nothing; done and delete work."""

import json

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient

from mealie.kh.notices.models import KhNotice
from mealie.kh.notifications import sender
from mealie.kh.notifications.models import KhPushSubscription
from mealie.kh.reports.models import KhBugReport
from mealie.kh.reports.service import MAX_TEXT, photo_path
from tests.kh.drafts.helpers import png
from tests.utils.fixture_schemas import TestUser

REPORTS = "/api/kh/reports"
ADMIN = "/api/kh/admin/reports"


@pytest.fixture
def pushes(monkeypatch: pytest.MonkeyPatch, unique_user: TestUser) -> list[tuple[str, dict]]:
    """Runs push jobs at once and records every push as (endpoint, payload)."""
    sent: list[tuple[str, dict]] = []
    session = unique_user.repos.session
    monkeypatch.setattr(sender, "_deliver", lambda row, payload: sent.append((row.endpoint, json.loads(payload))))
    monkeypatch.setattr(sender, "dispatch", lambda job, *args: job(session, *args))
    session.execute(sa.delete(KhPushSubscription))
    session.commit()
    return sent


def subscribe(api_client: TestClient, user: TestUser, endpoint: str) -> None:
    body = {"endpoint": endpoint, "keys": {"p256dh": "key", "auth": "auth"}}
    assert api_client.post("/api/kh/notifications/subscriptions", json=body, headers=user.token).status_code == 204


def report(api_client: TestClient, user: TestUser, text: str = "Speichern klappt nicht", **extra) -> dict:
    """Reports as USER and returns the response's JSON; EXTRA may hold page and files."""
    files = extra.pop("files", None)
    response = api_client.post(
        REPORTS, data={"text": text, **extra}, files=files, headers={**user.token, "User-Agent": "TestPhone/1.0"}
    )
    assert response.status_code == 201, response.text
    return response.json()


def listed(api_client: TestClient, admin: TestUser) -> list[dict]:
    response = api_client.get(ADMIN, headers=admin.token)
    assert response.status_code == 200
    return response.json()


def test_a_report_reaches_the_admins_list(api_client: TestClient, unique_user: TestUser, unique_admin: TestUser):
    created = report(api_client, unique_user, page="/g/home/r/kuchen")
    mine = next(item for item in listed(api_client, unique_admin) if item["id"] == created["id"])
    assert mine["text"] == "Speichern klappt nicht"
    assert mine["page"] == "/g/home/r/kuchen"
    assert mine["device"] == "TestPhone/1.0"
    assert mine["reporter"] == unique_user.full_name
    assert (mine["kind"], mine["done"], mine["hasPhoto"], bool(mine["version"])) == ("bug", False, False, True)


def test_an_idea_is_a_report_of_its_own_kind(
    api_client: TestClient, unique_user: TestUser, unique_admin: TestUser, pushes: list
):
    subscribe(api_client, unique_admin, "https://fcm.googleapis.com/fcm/send/admin")
    created = report(api_client, unique_user, text="Ein Knopf zum Drucken wäre schön", kind="idea")
    mine = next(item for item in listed(api_client, unique_admin) if item["id"] == created["id"])
    assert mine["kind"] == "idea"
    assert pushes[0][1]["title"] in ("Neuer Tipp", "New idea")  # in the admin's language
    session = unique_user.repos.session
    kinds = session.execute(sa.select(KhNotice.kind).where(KhNotice.group_id == unique_user.group_id)).scalars().all()
    assert "idea_report" in kinds


def test_an_unknown_kind_is_refused(api_client: TestClient, unique_user: TestUser):
    response = api_client.post(REPORTS, data={"text": "x", "kind": "spam"}, headers=unique_user.token)
    assert response.status_code == 422


def test_the_bell_and_a_push_tell_the_admins(
    api_client: TestClient, unique_user: TestUser, unique_admin: TestUser, pushes: list
):
    subscribe(api_client, unique_admin, "https://fcm.googleapis.com/fcm/send/admin")
    subscribe(api_client, unique_user, "https://fcm.googleapis.com/fcm/send/reporter")
    report(api_client, unique_user, text="Der Timer klingelt nicht")
    assert [endpoint for endpoint, _ in pushes] == ["https://fcm.googleapis.com/fcm/send/admin"]
    assert "Der Timer klingelt nicht" in pushes[0][1]["body"] and pushes[0][1]["url"].endswith("/fehler")
    session = unique_user.repos.session
    kinds = session.execute(
        sa.select(KhNotice.kind, KhNotice.provider).where(KhNotice.group_id == unique_user.group_id)
    ).all()
    assert ("bug_report", unique_user.full_name) in kinds


def test_an_admin_reporting_gets_no_push_of_their_own(
    api_client: TestClient, unique_admin: TestUser, unique_user: TestUser, pushes: list
):
    subscribe(api_client, unique_admin, "https://fcm.googleapis.com/fcm/send/admin")
    report(api_client, unique_admin)
    assert pushes == []


@pytest.mark.parametrize("text", ["", "   ", "x" * (MAX_TEXT + 1)])
def test_text_is_required_and_limited(api_client: TestClient, unique_user: TestUser, text: str):
    response = api_client.post(REPORTS, data={"text": text}, headers=unique_user.token)
    assert response.status_code == 422


def test_long_page_and_device_are_cut(api_client: TestClient, unique_user: TestUser, unique_admin: TestUser):
    created = report(api_client, unique_user, page="/g/" + "a" * 1000)
    mine = next(item for item in listed(api_client, unique_admin) if item["id"] == created["id"])
    assert len(mine["page"]) == 300


def test_a_photo_is_kept_and_shown_to_admins(api_client: TestClient, unique_user: TestUser, unique_admin: TestUser):
    created = report(api_client, unique_user, files={"file": ("bild.png", png(40, 30), "image/png")})
    mine = next(item for item in listed(api_client, unique_admin) if item["id"] == created["id"])
    assert mine["hasPhoto"] is True
    photo = api_client.get(f"{ADMIN}/{created['id']}/photo", headers=unique_admin.token)
    assert (photo.status_code, photo.headers["content-type"]) == (200, "image/webp")


def test_a_broken_photo_leaves_no_report(api_client: TestClient, unique_user: TestUser):
    session = unique_user.repos.session
    before = session.execute(sa.select(sa.func.count()).select_from(KhBugReport)).scalar_one()
    files = {"file": ("bild.png", b"not an image", "image/png")}
    response = api_client.post(REPORTS, data={"text": "Foto kaputt"}, files=files, headers=unique_user.token)
    assert response.status_code == 422
    assert session.execute(sa.select(sa.func.count()).select_from(KhBugReport)).scalar_one() == before


def test_only_admins_of_the_group_see_reports(
    api_client: TestClient, unique_user: TestUser, admin_user: TestUser, unique_admin: TestUser
):
    created = report(api_client, unique_user)
    assert api_client.get(ADMIN, headers=unique_user.token).status_code == 403
    assert created["id"] not in [item["id"] for item in listed(api_client, admin_user)]  # an admin of another group
    assert api_client.get(f"{ADMIN}/{created['id']}/photo", headers=admin_user.token).status_code == 404
    assert api_client.delete(f"{ADMIN}/{created['id']}", headers=admin_user.token).status_code == 404


def test_done_and_delete(api_client: TestClient, unique_user: TestUser, unique_admin: TestUser):
    created = report(api_client, unique_user, files={"file": ("bild.png", png(40, 30), "image/png")})
    url = f"{ADMIN}/{created['id']}"
    assert api_client.patch(url, json={"done": True}, headers=unique_admin.token).json()["done"] is True
    assert photo_path(created["id"]).exists()
    assert api_client.delete(url, headers=unique_admin.token).status_code == 204
    assert not photo_path(created["id"]).exists()
    assert created["id"] not in [item["id"] for item in listed(api_client, unique_admin)]
