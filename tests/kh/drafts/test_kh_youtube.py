"""KH: YouTube links through the official YouTube Data API v3 (D111): with KH_YOUTUBE_API_KEY a YouTube link becomes a
text draft of the video's title and description, also without the video helper. The API is a fake transport here,
never Google, and no AI is asked (D23)."""

import asyncio
from collections.abc import Callable

import httpx
import pytest
from fastapi.testclient import TestClient

from mealie.kh.drafts import youtube
from mealie.kh.drafts.youtube import video_id, youtube_text
from mealie.kh.features.settings import get_kh_settings
from tests.kh.drafts.helpers import get_draft, post_draft
from tests.utils.fixture_schemas import TestUser

KEY = "test-youtube-key"
VIDEO = "abcdefghijk"
LINK = f"https://www.youtube.com/watch?v={VIDEO}&si=shared"
DESCRIPTION = "Zutaten:\n200 g Mehl\n2 Eier\n1 Prise Salz\nZubereitung:\n1. Alles verrühren.\n2. Backen."

Handler = Callable[[httpx.Request], httpx.Response]


def api_answer(title: str = "Testkuchen", description: str = DESCRIPTION) -> httpx.Response:
    """The API's 200 answer for one made-up video."""
    return httpx.Response(
        200,
        json={
            "kind": "youtube#videoListResponse",
            "items": [
                {"id": VIDEO, "snippet": {"title": title, "description": description, "channelTitle": "Testkanal"}}
            ],
        },
    )


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> Callable[[Handler], list[httpx.Request]]:
    """Sets the key and answers the API's requests with HANDLER; returns the requests."""

    def use(handler: Handler) -> list[httpx.Request]:
        seen: list[httpx.Request] = []

        def answer(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            return handler(request)

        monkeypatch.setattr(get_kh_settings(), "youtube_api_key", KEY)
        monkeypatch.setattr(youtube, "TRANSPORT", httpx.MockTransport(answer))
        return seen

    return use


def read(url: str) -> str | None:
    return asyncio.run(youtube_text(url, get_kh_settings()))


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (LINK, VIDEO),
        (f"https://youtu.be/{VIDEO}?si=x", VIDEO),
        (f"https://m.youtube.com/watch?v={VIDEO}", VIDEO),
        (f"https://www.youtube.com/shorts/{VIDEO}", VIDEO),
        (f"https://music.youtube.com/watch?v={VIDEO}", VIDEO),
        (f"youtube.com/live/{VIDEO}", VIDEO),
        ("https://www.youtube.com/@testkanal", None),
        ("https://www.youtube.com/watch?v=short", None),
        (f"https://www.instagram.com/reel/{VIDEO}/", None),
        (f"https://notyoutube.com/watch?v={VIDEO}", None),
        ("http://[broken", None),
    ],
)
def test_the_video_id_comes_from_every_kind_of_youtube_link(url: str, expected: str | None):
    assert video_id(url) == expected


def test_title_and_description_are_one_text_and_the_key_stays_out_of_the_address(api):
    seen = api(lambda request: api_answer())
    assert read(LINK) == f"Testkuchen\n\n{DESCRIPTION}"
    assert seen[0].url.host == "www.googleapis.com"
    assert seen[0].url.params["id"] == VIDEO
    assert seen[0].headers["x-goog-api-key"] == KEY
    assert KEY not in str(seen[0].url)


@pytest.mark.parametrize(
    "answer",
    [
        httpx.Response(403, json={"error": {"message": "quota exceeded"}}),
        httpx.Response(200, json={"items": []}),  # private, removed or unknown video
        httpx.Response(200, content=b"not json"),
        httpx.Response(200, json={"items": [{"no": "snippet"}]}),
        httpx.Response(200, content=b"x" * (youtube.MAX_ANSWER_BYTES + 1)),
    ],
)
def test_an_api_that_does_not_deliver_gives_nothing(api, answer: httpx.Response):
    api(lambda request: answer)
    assert read(LINK) is None


def test_an_unreachable_api_gives_nothing(api):
    def fail(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline")

    api(fail)
    assert read(LINK) is None


def test_without_key_or_in_the_local_profile_the_api_is_not_asked(api, monkeypatch):
    seen = api(lambda request: api_answer())
    monkeypatch.setattr(get_kh_settings(), "profile", "lokal")
    assert read(LINK) is None
    monkeypatch.setattr(get_kh_settings(), "profile", "leicht")
    monkeypatch.setattr(get_kh_settings(), "youtube_api_key", None)
    assert read(LINK) is None
    assert seen == []


def test_without_key_a_youtube_link_alone_is_refused_as_before(api_client: TestClient, unique_user: TestUser):
    response = post_draft(api_client, unique_user, data={"url": LINK})
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "video_link"


def test_the_features_tell_the_frontend_about_youtube(api_client: TestClient, api):
    assert api_client.get("/api/kh/features").json()["youtube"] is False
    api(lambda request: api_answer())
    assert api_client.get("/api/kh/features").json()["youtube"] is True


def test_with_key_a_youtube_link_becomes_a_text_draft_read_without_ai(
    api_client: TestClient, unique_user: TestUser, fake_ai, api
):
    calls = fake_ai("recipe.json")
    api(lambda request: api_answer())
    response = post_draft(api_client, unique_user, data={"url": LINK})
    assert response.status_code == 201
    draft = get_draft(api_client, unique_user, response.json()["id"]).json()
    assert draft["status"] == "ready"
    assert draft["sourceType"] == "text"
    assert draft["sourceText"].startswith("Testkuchen")
    assert draft["recipe"]["name"] == "Testkuchen"
    assert draft["recipe"]["orgURL"] == draft["sourceUrl"]
    assert "youtube.com" in draft["sourceUrl"]
    assert calls == []  # D106: a clean description needs no AI


def test_with_key_a_description_that_links_its_recipe_page_is_read_from_that_page(
    api_client: TestClient, unique_user: TestUser, fake_ai, fake_page, api
):
    calls = fake_ai("recipe.json")
    fake_page("page.html")
    page = "https://rezepte.example/testkuchen"
    api(lambda request: api_answer(description=f"Lecker!\nZum Rezept: {page}"))
    response = post_draft(api_client, unique_user, data={"url": LINK})
    draft = get_draft(api_client, unique_user, response.json()["id"]).json()
    assert (draft["status"], draft["sourceType"], draft["sourceUrl"]) == ("ready", "link", page)
    assert draft["recipe"]["notes"][-1]["title"] == "Video"
    assert "youtube.com" in draft["recipe"]["notes"][-1]["text"]
    assert calls == []


def test_with_key_an_instagram_link_is_still_refused(api_client: TestClient, unique_user: TestUser, api):
    api(lambda request: api_answer())
    response = post_draft(api_client, unique_user, data={"url": "https://www.instagram.com/reel/abc123/"})
    assert response.status_code == 400


def test_a_failing_api_without_helper_ends_as_a_video_link_error(
    api_client: TestClient, unique_user: TestUser, fake_ai, api
):
    fake_ai("recipe.json")
    api(lambda request: httpx.Response(403, json={}))
    response = post_draft(api_client, unique_user, data={"url": LINK})
    draft = get_draft(api_client, unique_user, response.json()["id"]).json()
    assert draft["status"] == "failed"
    assert draft["error"] == "video_link"
