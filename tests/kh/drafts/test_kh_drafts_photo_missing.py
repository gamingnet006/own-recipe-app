"""KH: tests for a note whose photo did not come along: the mark Apple's Notes leaves in the text goes, the draft says
that a photo is missing (also after a retry), and the review adds photos by hand."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from threading import Barrier, BrokenBarrierError
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from mealie.kh.drafts.files import store_original
from mealie.kh.drafts.photo_marks import without_photo_marks
from mealie.kh.features.settings import get_kh_settings
from tests.kh.drafts.helpers import DRAFTS, get_draft, png, post_draft, post_file, zip_bytes
from tests.kh.drafts.test_kh_drafts_approve import stored_draft
from tests.kh.drafts.test_kh_drafts_dishes import TWO_DISHES
from tests.kh.drafts.test_kh_drafts_share_endpoint import only_draft, post_share
from tests.utils.fixture_schemas import TestUser

MARK = "\ufffc"
CLEAN = "Omas Apfelkuchen\n200 g Mehl, 100 g Butter, 3 Äpfel.\nAlles verrühren und 40 Minuten backen."
NOTE = CLEAN.replace("\n", f"\n{MARK}\n", 1)  # as Notes sends it: the mark stands where the photo was


def kinds(draft: dict[str, Any]) -> list[str]:
    """The kinds of the draft's hints."""
    return [warning["kind"] for warning in draft["warnings"]]


def add_photos(api_client: TestClient, user: TestUser, draft_id: str, *photos: bytes):
    """The answer to adding PHOTOS to a draft in the review."""
    files = [("images", (f"p{n}.png", photo, "image/png")) for n, photo in enumerate(photos)]
    return api_client.post(f"{DRAFTS}/{draft_id}/originals", headers=user.token, files=files)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (NOTE, (CLEAN, True)),
        (CLEAN, (CLEAN, False)),
        (f"Kuchen{MARK} mit Äpfeln", ("Kuchen mit Äpfeln", True)),
        (f"Kuchen\n {MARK} {MARK}\nMehl", ("Kuchen\nMehl", True)),
        (f"Eins\n \nZwei{MARK}\n\nDrei", ("Eins\n \nZwei\n\nDrei", True)),  # blank lines are the writer's own
        (MARK, ("", True)),
        ("", ("", False)),
    ],
)
def test_the_marks_are_taken_out(text: str, expected: tuple[str, bool]):
    assert without_photo_marks(text) == expected


def test_a_shared_note_without_its_photo_says_so(api_client: TestClient, unique_user: TestUser, fake_ai):
    """Shortcuts sent the note as a text file, the photo only as its mark in the text."""
    calls = fake_ai("recipe.json")
    response = post_share(api_client, unique_user, file=("Omas Apfelkuchen.txt", NOTE.encode()))
    assert response.json()["message"] == (
        "Ist im Eingang: 1 Entwurf. Ein Foto kam nicht mit, du kannst es beim Prüfen hinzufügen."
    )
    draft = only_draft(api_client, unique_user, response)
    assert draft["status"] == "ready" and "photo_missing" in kinds(draft)
    assert draft["sourceText"] == CLEAN and calls[-1]["content"] == CLEAN


def test_the_share_sentence_is_english_for_english_people(api_client: TestClient, unique_user: TestUser, fake_ai):
    fake_ai("recipe.json")
    headers = {**unique_user.token, "Accept-Language": "en-US"}
    body = api_client.post(f"{DRAFTS}/share", headers=headers, data={"text": NOTE}).json()
    assert body["message"] == (
        "It is in the inbox: 1 draft. A photo did not come along; you can add it when you review the draft."
    )


def test_a_note_with_its_photo_misses_nothing(api_client: TestClient, unique_user: TestUser, fake_ai):
    fake_ai("recipe.json")
    response = post_share(api_client, unique_user, file=("IMG_1.png", png(40, 30)), text=NOTE)
    assert response.json()["message"] == "Ist im Eingang: 1 Entwurf"
    draft = only_draft(api_client, unique_user, response)
    assert "photo_missing" not in kinds(draft) and draft["sourceText"] == CLEAN


def test_a_note_that_held_only_a_photo_makes_no_empty_draft(api_client: TestClient, unique_user: TestUser):
    assert post_draft(api_client, unique_user, data={"text": MARK}).status_code == 400
    skipped = post_file(api_client, unique_user, "Foto.txt", MARK.encode()).json()
    assert skipped == {"created": [], "skipped": [{"name": "Foto.txt", "reason": "empty"}]}


def test_a_zip_pairs_the_photo_or_says_it_is_missing(api_client: TestClient, unique_user: TestUser, fake_ai):
    fake_ai("recipe.json")
    archive = zip_bytes({"a.txt": NOTE.encode(), "a.png": png(40, 30), "b.txt": f"{NOTE} b".encode()})
    created = post_file(api_client, unique_user, "Notizen.zip", archive).json()["created"]
    drafts = [get_draft(api_client, unique_user, draft["id"]).json() for draft in created]
    assert [("photo_missing" in kinds(draft), len(draft["originalFiles"])) for draft in drafts] == [
        (False, 1),
        (True, 0),
    ]


def test_the_hint_stays_when_the_draft_is_read_again(api_client: TestClient, unique_user: TestUser, fake_ai):
    fake_ai(RuntimeError("recorded failure"))
    draft = post_draft(api_client, unique_user, data={"text": NOTE}).json()
    assert get_draft(api_client, unique_user, draft["id"]).json()["status"] == "failed"
    fake_ai("recipe.json")
    api_client.post(f"{DRAFTS}/{draft['id']}/retry", headers=unique_user.token)
    again = get_draft(api_client, unique_user, draft["id"]).json()
    assert again["status"] == "ready" and kinds(again).count("photo_missing") == 1


def test_the_first_of_several_dishes_keeps_the_hint(api_client: TestClient, unique_user: TestUser, fake_ai):
    fake_ai("recipe.json")
    draft = post_draft(api_client, unique_user, data={"text": f"{MARK}\n{TWO_DISHES}"}).json()
    first = get_draft(api_client, unique_user, draft["id"]).json()
    assert {"photo_missing", "several_dishes"} <= set(kinds(first))


def test_the_added_photo_becomes_the_cover_and_the_hint_goes(api_client: TestClient, unique_user: TestUser, fake_ai):
    fake_ai("recipe.json")
    draft_id = post_draft(api_client, unique_user, data={"text": NOTE}).json()["id"]
    response = add_photos(api_client, unique_user, draft_id, png(40, 30))
    assert response.status_code == 200, response.text
    draft = response.json()
    assert draft["originalFiles"] == ["original-1.webp"] and "photo_missing" not in kinds(draft)
    assert api_client.get(f"{DRAFTS}/{draft_id}/originals/1", headers=unique_user.token).status_code == 200
    slug = api_client.post(f"{DRAFTS}/{draft_id}/approve", json={"force": True}, headers=unique_user.token).json()[
        "slug"
    ]
    assert api_client.get(f"/api/recipes/{slug}", headers=unique_user.token).json()["image"]


def test_more_photos_go_behind_the_ones_there_are(api_client: TestClient, unique_user: TestUser, fake_ai, monkeypatch):
    fake_ai("recipe.json")
    files = [("images", (f"p{n}.png", png(40 + n, 30), "image/png")) for n in range(2)]
    draft_id = post_draft(api_client, unique_user, files=files).json()["id"]
    api_client.put(f"{DRAFTS}/{draft_id}/originals/order", json={"order": [2, 1]}, headers=unique_user.token)
    names = add_photos(api_client, unique_user, draft_id, png(90, 30)).json()["originalFiles"]
    assert names == ["original-2.webp", "original-1.webp", "original-3.webp"]
    monkeypatch.setattr(get_kh_settings(), "draft_max_images", 3)
    refused = add_photos(api_client, unique_user, draft_id, png(90, 30))
    assert refused.status_code == 400 and refused.json()["detail"] == {"code": "too_many_images"}


def test_photos_added_at_the_same_time_all_stay(
    api_client: TestClient, unique_user: TestUser, fake_ai, monkeypatch: pytest.MonkeyPatch
):
    """Two people, or the two buttons of the review: each photo gets a number of its own."""
    fake_ai("recipe.json")
    draft_id = post_draft(api_client, unique_user, data={"text": NOTE}).json()["id"]
    both = Barrier(2)

    def store(*args: Any) -> str:
        """Stores once both uploads are here, or alone after half a second, because the other one has to wait."""
        with suppress(BrokenBarrierError):
            both.wait(timeout=0.5)
        return store_original(*args)

    monkeypatch.setattr("mealie.kh.drafts.service.store_original", store)
    with ThreadPoolExecutor() as pool:
        added = pool.map(lambda width: add_photos(api_client, unique_user, draft_id, png(width, 30)), (40, 50))
        assert [response.status_code for response in added] == [200, 200]
    draft = get_draft(api_client, unique_user, draft_id).json()
    assert draft["originalFiles"] == ["original-1.webp", "original-2.webp"]


def test_photos_are_checked_like_at_the_intake(api_client: TestClient, unique_user: TestUser, fake_ai):
    fake_ai("recipe.json")
    draft_id = post_draft(api_client, unique_user, data={"text": NOTE}).json()["id"]
    refused = add_photos(api_client, unique_user, draft_id, b"kein Bild")
    assert refused.status_code == 400 and refused.json()["detail"] == {"code": "not_an_image"}
    assert add_photos(api_client, unique_user, draft_id).status_code == 422  # no photo at all
    assert get_draft(api_client, unique_user, draft_id).json()["originalFiles"] == []


@pytest.mark.parametrize("status", ["working", "waiting", "failed", "approved"])
def test_only_a_ready_draft_takes_photos(api_client: TestClient, session: Session, unique_user: TestUser, status: str):
    draft = stored_draft(session, unique_user, status=status, source_type="text", source_text=CLEAN)
    assert add_photos(api_client, unique_user, str(draft.id), png(40, 30)).status_code == 409


def test_another_households_draft_takes_no_photo(
    api_client: TestClient, unique_user: TestUser, h2_user: TestUser, fake_ai
):
    fake_ai("recipe.json")
    draft_id = post_draft(api_client, unique_user, data={"text": NOTE}).json()["id"]
    assert add_photos(api_client, h2_user, draft_id, png(40, 30)).status_code == 404
