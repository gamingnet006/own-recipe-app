"""KH: the optional own video helper (D103): with KH_VIDEO_HELPER_URL and KH_VIDEO_HELPER_TOKEN a video link becomes a
draft from the helper's description (and, without a recipe in it and with Whisper, its sound). Helper and Whisper are
fake transports here, never real services, and the AI is a recorded answer (D23)."""

import asyncio
from collections.abc import Callable

import httpx
import pytest
from fastapi.testclient import TestClient

from mealie.kh.amounts.parse import has_amount
from mealie.kh.drafts import video_helper, whisper
from mealie.kh.drafts.files import draft_dir
from mealie.kh.drafts.recognize import error_code
from mealie.kh.drafts.video_helper import VideoHelperError, download_audio, fetch_post, looks_like_recipe
from mealie.kh.features.settings import KhSettings, get_kh_settings
from tests.kh.drafts.helpers import get_draft, post_draft
from tests.utils.fixture_schemas import TestUser

REEL = "https://www.instagram.com/reel/abc123/"
TOKEN = "test-token"
RECIPE_CAPTION = "Zutaten:\n200 g Mehl\n2 Eier\n1 Prise Salz\nAlles verrühren und backen."
NO_RECIPE_CAPTION = "Heute gibt's was Leckeres! #food"
TRANSCRIPT = "Wir nehmen 200 g Mehl und 2 Eier."
AUDIO_PATH = "/api/audio/one-time-id"

Handler = Callable[[httpx.Request], httpx.Response]


def helper_answer(description: str, *, audio: bool = False) -> httpx.Response:
    """The helper's 200 answer for a made-up post."""
    body = {"title": "Omas Kuchen", "description": description, "uploader": "oma", "duration": 30, "source_url": REEL}
    if audio:
        body["audio_url"] = AUDIO_PATH
    return httpx.Response(200, json=body)


@pytest.fixture
def helper(monkeypatch: pytest.MonkeyPatch) -> Callable[[Handler], list[httpx.Request]]:
    """Switches the video helper on and answers its requests (and Whisper's) with HANDLER; returns the requests."""

    def use(handler: Handler) -> list[httpx.Request]:
        seen: list[httpx.Request] = []

        def answer(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            if request.url.host == "whisper":
                return httpx.Response(200, json={"text": TRANSCRIPT})
            return handler(request)

        settings = get_kh_settings()
        monkeypatch.setattr(settings, "video_helper_url", "http://helper:8080")
        monkeypatch.setattr(settings, "video_helper_token", TOKEN)
        monkeypatch.setattr(video_helper, "TRANSPORT", httpx.MockTransport(answer))
        monkeypatch.setattr(whisper, "TRANSPORT", httpx.MockTransport(answer))
        return seen

    return use


@pytest.fixture
def with_whisper(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_kh_settings(), "whisper_url", "http://whisper:8000")


def post_reel(api_client: TestClient, user: TestUser) -> dict:
    """Shares the video link alone and returns the finished draft."""
    response = post_draft(api_client, user, data={"url": REEL})
    assert response.status_code == 201
    return get_draft(api_client, user, response.json()["id"]).json()


def caption_handler(description: str, audio_description: str | None = None) -> Handler:
    """A helper that knows the post (the same description with or without the sound) and serves its audio."""

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == AUDIO_PATH:
            return httpx.Response(200, content=b"not really audio", headers={"content-type": "audio/mp4"})
        wants_audio = b'"audio":true' in request.content.replace(b" ", b"")
        return helper_answer(audio_description or description, audio=wants_audio)

    return handle


# --- looks_like_recipe and has_amount ---


@pytest.mark.parametrize(
    ("line", "expected"),
    [("200 g Mehl", True), ("- ½ TL Salz", True), ("2 Eier", True), ("1 1/2 cups flour", True), ("• 3 Äpfel", True),
     ("2024", False), ("Zutaten:", False), ("#food", False), ("", False)],
)  # fmt: skip
def test_a_line_with_an_amount_and_a_food_is_an_ingredient_line(line: str, expected: bool):
    assert has_amount(line) is expected


def test_two_ingredient_lines_make_a_recipe_one_does_not():
    assert looks_like_recipe(RECIPE_CAPTION)
    assert looks_like_recipe("Omas Kuchen\n\n200 g Mehl\n2 Eier")
    assert not looks_like_recipe("Omas Kuchen\n200 g Mehl")
    assert not looks_like_recipe(NO_RECIPE_CAPTION)
    assert video_helper.MIN_INGREDIENT_LINES == 2


# --- accepting the link ---


def test_without_both_settings_a_video_link_alone_is_refused(
    api_client: TestClient, unique_user: TestUser, monkeypatch
):
    monkeypatch.setattr(get_kh_settings(), "video_helper_url", "http://helper:8080")  # the token is missing
    response = post_draft(api_client, unique_user, data={"url": REEL})
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "video_link"


def test_text_that_comes_with_the_link_still_wins_and_the_helper_is_not_asked(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper
):
    fake_ai("recipe.json")
    seen = helper(caption_handler(RECIPE_CAPTION))
    response = post_draft(api_client, unique_user, data={"url": REEL, "text": "Mein Text: 200 g Mehl."})
    draft = get_draft(api_client, unique_user, response.json()["id"]).json()
    assert draft["status"] == "ready"
    assert seen == []


def test_the_features_tell_the_frontend_about_the_helper(api_client: TestClient, helper):
    assert api_client.get("/api/kh/features").json()["videoHelper"] is False
    helper(caption_handler(RECIPE_CAPTION))
    assert api_client.get("/api/kh/features").json()["videoHelper"] is True


# --- recognizing ---


def test_a_description_with_a_recipe_makes_a_text_draft_and_the_link_stays_the_source(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, with_whisper
):
    calls = fake_ai("recipe.json")
    seen = helper(caption_handler(RECIPE_CAPTION))
    draft = post_reel(api_client, unique_user)
    assert draft["status"] == "ready"
    assert draft["sourceType"] == "text"
    assert draft["sourceUrl"] == REEL
    assert draft["recipe"]["orgURL"] == REEL
    assert calls == [{"content": f"Omas Kuchen\n\n{RECIPE_CAPTION}", "translate_language": None}]
    assert [request.url.path for request in seen] == ["/api/fetch"]  # no sound needed
    assert seen[0].headers["authorization"] == f"Bearer {TOKEN}"
    assert b'"audio":false' in seen[0].content.replace(b" ", b"")


def test_a_description_without_a_recipe_fetches_the_sound_and_adds_the_transcript(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, with_whisper
):
    calls = fake_ai("recipe.json")
    seen = helper(caption_handler(NO_RECIPE_CAPTION))
    draft = post_reel(api_client, unique_user)
    assert draft["status"] == "ready"
    assert calls == [{"content": f"Omas Kuchen\n\n{NO_RECIPE_CAPTION}\n\n{TRANSCRIPT}", "translate_language": None}]
    paths = [request.url.path for request in seen]
    assert paths == ["/api/fetch", "/api/fetch", AUDIO_PATH, "/v1/audio/transcriptions"]
    assert seen[2].headers["authorization"] == f"Bearer {TOKEN}"  # the one-time download is asked with the token too
    assert b'name="language"' not in seen[3].content  # no language given: Whisper detects German or English itself
    assert not (draft_dir(draft["id"]) / whisper.MEDIA_FILE).exists()  # the sound is gone once transcribed


def test_without_whisper_only_the_description_is_read(api_client: TestClient, unique_user: TestUser, fake_ai, helper):
    calls = fake_ai("recipe.json")
    seen = helper(caption_handler(NO_RECIPE_CAPTION))
    draft = post_reel(api_client, unique_user)
    assert draft["status"] == "ready"
    assert calls == [{"content": f"Omas Kuchen\n\n{NO_RECIPE_CAPTION}", "translate_language": None}]
    assert [request.url.path for request in seen] == ["/api/fetch"]


def test_nothing_to_read_and_no_whisper_is_no_recipe_data(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper
):
    fake_ai("recipe.json")
    helper(lambda request: httpx.Response(200, json={"title": "", "description": None}))
    draft = post_reel(api_client, unique_user)
    assert (draft["status"], draft["error"]) == ("failed", "no_recipe_data")


@pytest.mark.parametrize(
    ("handler", "code"),
    [
        (lambda request: (_ for _ in ()).throw(httpx.ConnectError("down")), "video_helper_unreachable"),
        (lambda request: (_ for _ in ()).throw(httpx.ReadTimeout("slow")), "video_helper_unreachable"),
        (lambda request: httpx.Response(401, json={"error": "token"}), "video_helper_failed"),
        (lambda request: httpx.Response(422, json={"error": "private post"}), "video_helper_failed"),
        (lambda request: httpx.Response(503), "video_helper_failed"),
        (lambda request: httpx.Response(200, text="<html>not json</html>"), "video_helper_failed"),
        (lambda request: httpx.Response(200, json={"title": ["a list"]}), "video_helper_failed"),
    ],
)
def test_a_helper_that_does_not_deliver_fails_the_draft_with_its_code(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, handler: Handler, code: str
):
    fake_ai("recipe.json")
    helper(handler)
    draft = post_reel(api_client, unique_user)
    assert (draft["status"], draft["error"]) == ("failed", code)


# --- the helper client ---


def run(coroutine):
    return asyncio.run(coroutine)


def test_the_helpers_own_error_text_is_not_shown_to_the_user(helper):
    helper(lambda request: httpx.Response(422, json={"error": "secret detail"}))
    with pytest.raises(VideoHelperError) as caught:
        run(fetch_post(REEL, get_kh_settings()))
    assert "secret detail" not in str(caught.value)
    assert error_code(caught.value) == "video_helper_failed"


def test_a_long_description_is_cut_at_the_text_limit(helper, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(get_kh_settings(), "draft_max_text", 10)
    helper(lambda request: helper_answer("x" * 50))
    assert run(fetch_post(REEL, get_kh_settings()))["description"] == "x" * 10


@pytest.mark.parametrize("path", ["https://evil.example/a.m4a", "/other/path", "//evil.example/api/audio/x", None])
def test_a_sound_address_outside_the_audio_path_is_refused(helper, path: str | None):
    body = {"title": "t", "description": "d", "audio_url": path}
    helper(lambda request: httpx.Response(200, json=body))
    with pytest.raises(VideoHelperError):
        run(fetch_post(REEL, get_kh_settings(), audio=True))


def test_a_download_outside_the_audio_path_never_leaves_the_helper(helper, unique_user: TestUser):
    seen = helper(lambda request: httpx.Response(200, content=b"x"))
    for path in ("https://evil.example/x", "/api/audio/../fetch"):
        with pytest.raises(VideoHelperError):
            run(download_audio("d1", path, get_kh_settings()))
    assert seen == []


def test_a_sound_over_the_media_limit_is_refused_and_removed(helper, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(get_kh_settings(), "draft_max_media_mb", 1)
    helper(lambda request: httpx.Response(200, content=b"x" * (1024 * 1024 + 1)))
    draft_id = "00000000-0000-0000-0000-00000000d103"
    with pytest.raises(VideoHelperError) as caught:
        run(download_audio(draft_id, AUDIO_PATH, get_kh_settings()))
    assert caught.value.code == "video_helper_failed"
    assert not whisper.media_path(draft_id).exists()


def test_the_helper_is_on_only_with_address_and_token():
    assert not KhSettings(video_helper_url="http://helper:8080").video_helper_on
    assert not KhSettings(video_helper_token=TOKEN).video_helper_on
    assert KhSettings(video_helper_url="http://helper:8080", video_helper_token=TOKEN).video_helper_on
