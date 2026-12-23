"""KH: the optional own video helper (D103): with KH_VIDEO_HELPER_URL and KH_VIDEO_HELPER_TOKEN a video link becomes a
draft from the helper's description (and, without a recipe in it and with Whisper, its sound). Helper and Whisper are
fake transports here, never real services, and the AI is a recorded answer (D23)."""

import asyncio
from collections.abc import Callable

import httpx
import pytest
from fastapi.testclient import TestClient

from mealie.core.exceptions import RateLimitError
from mealie.db.models._model_utils.datetime import get_utc_now
from mealie.kh.amounts.parse import has_amount
from mealie.kh.drafts import recognize, video_helper, whisper, youtube
from mealie.kh.drafts.files import draft_dir
from mealie.kh.drafts.recognize import error_code
from mealie.kh.drafts.video import is_helper_link, is_video_link
from mealie.kh.drafts.video_helper import (
    VideoHelperError,
    download_audio,
    download_image,
    fetch_post,
    has_full_recipe,
)
from mealie.kh.features.settings import KhSettings, get_kh_settings
from mealie.kh.i18n.messages import say
from mealie.schema.recipe.recipe import RecipeDraft
from mealie.services.recipe.recipe_data_service import RecipeDataService
from tests.kh.drafts.helpers import DRAFTS, get_draft, png, post_draft
from tests.utils.fixture_schemas import TestUser

REEL = "https://www.instagram.com/reel/abc123/"
PIN = "https://de.pinterest.com/pin/12345/"
PIN_PAGE = "https://rezepte.example/omas-kuchen"
TOKEN = "test-token"
RECIPE_CAPTION = "Zutaten:\n200 g Mehl\n2 Eier\n1 Prise Salz\nZubereitung:\nAlles verrühren und backen."
BULLET_CAPTION = "Testkuchen Zutaten: • 200g Mehl • 2 Eier • 100 ml Milch Zubereitung: alles verrühren."
INGREDIENTS_ONLY = "Testkuchen\n\n200 g Mehl\n2 Eier\n100 ml Milch"
NO_RECIPE_CAPTION = "Heute gibt's was Leckeres! #food"
TRANSCRIPT = "Wir nehmen 200 g Mehl und 2 Eier."
AUDIO_PATH = "/api/audio/one-time-id"
IMAGE_PATH = "/api/image/one-time-id"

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


# --- has_full_recipe and has_amount ---


@pytest.mark.parametrize(
    ("line", "expected"),
    [("200 g Mehl", True), ("- ½ TL Salz", True), ("2 Eier", True), ("1 1/2 cups flour", True), ("• 3 Äpfel", True),
     ("2024", False), ("Zutaten:", False), ("#food", False), ("", False)],
)  # fmt: skip
def test_a_line_with_an_amount_and_a_food_is_an_ingredient_line(line: str, expected: bool):
    assert has_amount(line) is expected


def test_a_full_recipe_needs_two_ingredient_lines_and_visible_steps():
    assert has_full_recipe(f"Omas Kuchen\n\n{RECIPE_CAPTION}")  # the helper's title comes first
    assert not has_full_recipe("Omas Kuchen\n\n200 g Mehl\n2 Eier")
    assert not has_full_recipe("Omas Kuchen\n200 g Mehl\nZubereitung: rühren")
    assert not has_full_recipe(INGREDIENTS_ONLY)
    assert has_full_recipe(f"{INGREDIENTS_ONLY}\n1. Alles verrühren.")
    assert has_full_recipe(f"{INGREDIENTS_ONLY}\n2) Backen.")
    assert has_full_recipe(f"{INGREDIENTS_ONLY}\nUnd so geht's: rühren")
    assert not has_full_recipe(NO_RECIPE_CAPTION)
    assert has_full_recipe(BULLET_CAPTION)
    assert not has_full_recipe("Testkuchen Zubereitung: • 200g Mehl")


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
    assert draft["recipe"]["orgURL"] == REEL  # the recipe still says where it came from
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
    assert calls == []  # D106: a clean description needs no AI
    assert draft["recipe"]["name"] == "Omas Kuchen"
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
    # the transcript is a section of its own under a heading that tells the AI what it is
    heading = say("sound_heading")
    content = f"Omas Kuchen\n\n{NO_RECIPE_CAPTION}\n\n{heading}\n{TRANSCRIPT}"
    assert calls == [{"content": content, "translate_language": None}]
    paths = [request.url.path for request in seen]
    assert paths == ["/api/fetch", "/api/fetch", AUDIO_PATH, "/v1/audio/transcriptions"]
    assert seen[2].headers["authorization"] == f"Bearer {TOKEN}"  # the one-time download is asked with the token too
    assert b"\r\nde\r\n" in seen[3].content  # no language in the caption or the settings: German
    assert not (draft_dir(draft["id"]) / whisper.MEDIA_FILE).exists()  # the sound is gone once transcribed


def test_a_one_line_bullet_caption_is_a_recipe_and_needs_no_sound(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, with_whisper
):
    fake_ai("recipe.json")
    seen = helper(caption_handler(BULLET_CAPTION))
    assert post_reel(api_client, unique_user)["status"] == "ready"
    assert [request.url.path for request in seen] == ["/api/fetch"]


def test_ingredients_without_steps_still_fetch_the_sound(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, with_whisper
):
    calls = fake_ai("recipe.json")
    seen = helper(caption_handler(INGREDIENTS_ONLY))
    assert post_reel(api_client, unique_user)["status"] == "ready"
    assert [request.url.path for request in seen][-1] == "/v1/audio/transcriptions"
    assert TRANSCRIPT in calls[0]["content"]


def test_ingredients_with_numbered_steps_need_no_sound(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, with_whisper
):
    fake_ai("recipe.json")
    seen = helper(caption_handler(f"{INGREDIENTS_ONLY}\n1. Alles verrühren.\n2. Backen."))
    assert post_reel(api_client, unique_user)["status"] == "ready"
    assert [request.url.path for request in seen] == ["/api/fetch"]


def test_an_empty_transcript_keeps_the_description(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, with_whisper, monkeypatch: pytest.MonkeyPatch
):
    calls = fake_ai("recipe.json")
    helper(caption_handler(INGREDIENTS_ONLY))

    async def silent(*args, **kwargs) -> str:
        return ""  # a video with music only

    monkeypatch.setattr(recognize, "transcribe", silent)
    assert post_reel(api_client, unique_user)["status"] == "ready"
    assert calls == [{"content": f"Omas Kuchen\n\n{INGREDIENTS_ONLY}", "translate_language": None}]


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


# --- Pinterest ---


def pin_handler(recipe_url: str | None) -> Handler:
    """A helper that answers a pin with a description without a recipe and, maybe, the page the pin links to."""

    def handle(request: httpx.Request) -> httpx.Response:
        body = {"title": "Kuchen", "description": NO_RECIPE_CAPTION, "recipe_url": recipe_url}
        return httpx.Response(200, json=body)

    return handle


def post_pin(api_client: TestClient, user: TestUser) -> dict:
    """Shares the Pinterest link alone and returns the finished draft."""
    response = post_draft(api_client, user, data={"url": PIN})
    assert response.status_code == 201
    return get_draft(api_client, user, response.json()["id"]).json()


@pytest.mark.parametrize(
    ("url", "helper_link", "video_link"),
    [("https://pin.it/abc", True, False), ("https://de.pinterest.com/pin/1/", True, False),
     ("https://pinterest.com.au/pin/1/", True, False), ("https://www.instagram.com/reel/a/", True, True),
     ("https://pinterest.evil.com/pin/1/", False, False), ("https://evilpin.it/a", False, False)],
)  # fmt: skip
def test_helper_links_are_video_sites_and_pinterest_but_only_video_sites_are_video_links(
    url: str, helper_link: bool, video_link: bool
):
    assert is_helper_link(url) is helper_link
    assert is_video_link(url) is video_link


def test_a_pin_with_a_recipe_page_is_read_from_that_page_and_it_becomes_the_source(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, with_whisper, monkeypatch: pytest.MonkeyPatch
):
    calls = fake_ai("recipe.json")
    pages: list[str] = []

    async def page_recipe(url: str, *args) -> tuple[RecipeDraft, bool] | None:
        pages.append(url)
        return None  # no structured data: the AI reads the page

    monkeypatch.setattr(recognize, "read_page_recipe", page_recipe)
    seen = helper(pin_handler(PIN_PAGE))
    draft = post_pin(api_client, unique_user)
    assert draft["status"] == "ready"
    assert (draft["sourceType"], draft["sourceUrl"]) == ("link", PIN_PAGE)
    assert draft["recipe"]["orgURL"] == PIN_PAGE
    assert pages == [PIN_PAGE]
    assert calls == [{"url": PIN_PAGE, "translate_language": None}]
    assert [request.url.path for request in seen] == ["/api/fetch"]  # no sound, Whisper or not


@pytest.mark.parametrize("recipe_url", [None, "https://pin.it/xyz", "https://www.pinterest.com/pin/2/", "ftp://x/y"])
def test_a_pin_without_a_usable_recipe_page_uses_its_description_and_never_asks_for_sound(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, with_whisper, recipe_url: str | None
):
    calls = fake_ai("recipe.json")
    seen = helper(pin_handler(recipe_url))
    draft = post_pin(api_client, unique_user)
    assert draft["status"] == "ready"
    assert (draft["sourceType"], draft["sourceUrl"]) == ("text", PIN)
    assert calls == [{"content": f"Kuchen\n\n{NO_RECIPE_CAPTION}", "translate_language": None}]
    assert [request.url.path for request in seen] == ["/api/fetch"]


def test_without_the_helper_a_pinterest_link_is_a_normal_page_link(
    api_client: TestClient, unique_user: TestUser, fake_ai, fake_page, monkeypatch: pytest.MonkeyPatch
):
    calls = fake_ai("recipe.json")
    fake_page(None)

    async def never(*args, **kwargs):
        raise AssertionError("the helper must not be asked")

    monkeypatch.setattr(recognize, "fetch_post", never)
    draft = post_pin(api_client, unique_user)
    assert (draft["status"], draft["sourceType"], draft["sourceUrl"]) == ("ready", "link", PIN)
    assert calls == [{"url": PIN, "translate_language": None}]


# --- the pin note ---


def test_a_pin_with_a_recipe_page_keeps_the_pin_as_a_note(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, monkeypatch: pytest.MonkeyPatch
):
    fake_ai("recipe.json")

    async def page_recipe(url: str, *args) -> tuple[RecipeDraft, bool] | None:
        return None

    monkeypatch.setattr(recognize, "read_page_recipe", page_recipe)
    helper(pin_handler(PIN_PAGE))
    notes = post_pin(api_client, unique_user)["recipe"]["notes"]
    assert [(note["title"], note["text"]) for note in notes][-1] == ("Gefunden auf Pinterest", PIN)


def test_the_pin_note_is_in_the_language_of_the_person(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, monkeypatch: pytest.MonkeyPatch
):
    fake_ai("recipe.json")

    async def page_recipe(url: str, *args) -> tuple[RecipeDraft, bool] | None:
        return None

    monkeypatch.setattr(recognize, "read_page_recipe", page_recipe)
    monkeypatch.setattr(recognize, "person_locale", lambda *args: "en-US")
    helper(pin_handler(PIN_PAGE))
    assert post_pin(api_client, unique_user)["recipe"]["notes"][-1]["title"] == "Found on Pinterest"


def test_a_pin_without_a_recipe_page_gets_no_note(api_client: TestClient, unique_user: TestUser, fake_ai, helper):
    fake_ai("recipe.json")
    helper(pin_handler(None))
    assert all(note["text"] != PIN for note in post_pin(api_client, unique_user)["recipe"]["notes"])


def read_again(api_client: TestClient, user: TestUser, draft: dict) -> dict:
    """Taps "Try again" on a draft and returns it when it is done."""
    assert api_client.post(f"{DRAFTS}/{draft['id']}/retry", headers=user.token).status_code == 200
    return get_draft(api_client, user, draft["id"]).json()


def test_a_video_draft_that_waited_for_the_ai_keeps_its_link_as_the_source(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, with_whisper
):
    fake_ai(RateLimitError())
    helper(caption_handler(NO_RECIPE_CAPTION))
    waiting = post_reel(api_client, unique_user)
    assert waiting["status"] == "waiting"
    fake_ai("recipe.json")
    draft = read_again(api_client, unique_user, waiting)
    assert (draft["status"], draft["recipe"]["orgURL"]) == ("ready", REEL)


def test_a_pin_that_waited_for_the_ai_still_leads_to_its_page_and_names_the_pin(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, monkeypatch: pytest.MonkeyPatch
):
    async def page_recipe(url: str, *args) -> tuple[RecipeDraft, bool] | None:
        return None

    monkeypatch.setattr(recognize, "read_page_recipe", page_recipe)
    fake_ai(RateLimitError())
    helper(pin_handler(PIN_PAGE))
    waiting = post_pin(api_client, unique_user)
    assert (waiting["status"], waiting["sourceUrl"]) == ("waiting", PIN)  # the page is the source once it is read
    fake_ai("recipe.json")
    draft = read_again(api_client, unique_user, waiting)
    assert (draft["status"], draft["sourceUrl"], draft["recipe"]["orgURL"]) == ("ready", PIN_PAGE, PIN_PAGE)
    assert (draft["recipe"]["notes"][-1]["title"], draft["recipe"]["notes"][-1]["text"]) == (
        "Gefunden auf Pinterest",
        PIN,
    )


def test_the_page_a_pin_led_to_is_known_when_the_same_page_comes_again(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, monkeypatch: pytest.MonkeyPatch
):
    fake_ai("recipe.json")

    async def page_recipe(url: str, *args) -> tuple[RecipeDraft, bool] | None:
        return None

    monkeypatch.setattr(recognize, "read_page_recipe", page_recipe)
    helper(pin_handler(PIN_PAGE))
    pin = post_pin(api_client, unique_user)
    page = post_draft(api_client, unique_user, data={"url": PIN_PAGE}).json()
    hints = get_draft(api_client, unique_user, page["id"]).json()["warnings"]
    assert "duplicate_link" in [hint["kind"] for hint in hints if hint["draftId"] == pin["id"]]


# --- the recipe link in the description (D112) ---

LINKED = f"Heute gibt's Kuchen!\nHier geht's zum Rezept: {PIN_PAGE}\nInstagram: https://www.instagram.com/oma"


def test_a_description_that_links_its_recipe_page_is_read_from_that_page_without_sound_or_ai(
    api_client: TestClient, unique_user: TestUser, fake_ai, fake_page, helper, with_whisper
):
    calls = fake_ai("recipe.json")
    fake_page("page.html")
    seen = helper(caption_handler(LINKED))
    draft = post_reel(api_client, unique_user)
    assert draft["status"] == "ready"
    assert (draft["sourceType"], draft["sourceUrl"]) == ("link", PIN_PAGE)
    assert draft["recipe"]["orgURL"] == PIN_PAGE
    assert [(note["title"], note["text"]) for note in draft["recipe"]["notes"]][-1] == ("Video", REEL)
    assert calls == []  # the page's own recipe data
    assert [request.url.path for request in seen] == ["/api/fetch"]  # no sound


def test_a_linked_page_without_recipe_data_leaves_description_and_sound_as_before(
    api_client: TestClient, unique_user: TestUser, fake_ai, fake_page, helper, with_whisper
):
    fake_ai("recipe.json")
    fake_page(None)
    seen = helper(caption_handler(LINKED))
    draft = post_reel(api_client, unique_user)
    assert (draft["status"], draft["sourceType"], draft["sourceUrl"]) == ("ready", "text", REEL)
    paths = [request.url.path for request in seen]
    assert paths == ["/api/fetch", "/api/fetch", AUDIO_PATH, "/v1/audio/transcriptions"]


def test_a_linked_page_that_cannot_be_read_leaves_the_description(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, monkeypatch: pytest.MonkeyPatch
):
    fake_ai("recipe.json")

    async def page_down(*args) -> tuple[RecipeDraft, bool] | None:
        raise httpx.ConnectError("down")

    monkeypatch.setattr(recognize, "read_page_recipe", page_down)
    helper(caption_handler(LINKED))
    draft = post_reel(api_client, unique_user)
    assert (draft["status"], draft["sourceType"], draft["sourceUrl"]) == ("ready", "text", REEL)


# --- the cover image ---


def with_cover(inner: Handler, image: httpx.Response | None = None, path: str = IMAGE_PATH) -> Handler:
    """A helper that offers PATH as the cover image of every post and serves IMAGE (a small PNG by default)."""
    served = image or httpx.Response(200, content=png(40, 30), headers={"content-type": "image/png"})

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == IMAGE_PATH:
            return served
        answer = inner(request)
        if request.url.path == "/api/fetch":
            return httpx.Response(200, json={**answer.json(), "image_url": path})
        return answer

    return handle


def approved_image_exists(api_client: TestClient, user: TestUser, draft_id: str) -> bool:
    """Approves the draft and tells whether the saved recipe has an image file."""
    slug = api_client.post(f"{DRAFTS}/{draft_id}/approve", json={}, headers=user.token).json()["slug"]
    recipe = api_client.get(f"/api/recipes/{slug}", headers=user.token).json()
    return bool(recipe["image"]) and (RecipeDataService(recipe["id"]).dir_image / "original.webp").exists()


def test_the_helpers_cover_image_becomes_the_recipes_image(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper
):
    fake_ai("recipe.json")
    seen = helper(with_cover(caption_handler(RECIPE_CAPTION)))
    draft = post_reel(api_client, unique_user)
    assert (draft["status"], draft["originalFiles"]) == ("ready", ["original-1.webp"])
    assert seen[1].url.path == IMAGE_PATH
    assert seen[1].headers["authorization"] == f"Bearer {TOKEN}"
    assert approved_image_exists(api_client, unique_user, draft["id"])


@pytest.mark.parametrize(
    "image",
    [
        httpx.Response(404),
        httpx.Response(200, content=b"<html>", headers={"content-type": "text/html"}),
        httpx.Response(200, content=b"not an image", headers={"content-type": "image/png"}),
        httpx.Response(200, content=b"x" * (6 * 1024 * 1024), headers={"content-type": "image/png"}),
    ],
)
def test_a_cover_image_that_fails_leaves_a_ready_draft_without_image(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, image: httpx.Response
):
    fake_ai("recipe.json")
    helper(with_cover(caption_handler(RECIPE_CAPTION), image))
    draft = post_reel(api_client, unique_user)
    assert (draft["status"], draft["originalFiles"]) == ("ready", [])


def test_a_cover_image_path_outside_the_image_path_is_never_asked_for(helper):
    seen = helper(lambda request: httpx.Response(200, content=b"x"))
    for path in ("https://evil.example/x.png", "/api/image/../fetch", "/other/path"):
        with pytest.raises(VideoHelperError):
            run(download_image(path, get_kh_settings()))
    assert seen == []


def test_a_pin_without_a_picture_on_its_page_takes_the_helpers_cover(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, monkeypatch: pytest.MonkeyPatch
):
    fake_ai("recipe.json")

    async def page_recipe(url: str, *args) -> tuple[RecipeDraft, bool] | None:
        return None

    monkeypatch.setattr(recognize, "read_page_recipe", page_recipe)
    helper(with_cover(pin_handler(PIN_PAGE)))
    draft = post_pin(api_client, unique_user)
    assert (draft["sourceType"], draft["originalFiles"]) == ("link", ["original-1.webp"])


def test_a_pin_whose_page_has_a_picture_keeps_that_one(
    api_client: TestClient, unique_user: TestUser, helper, monkeypatch: pytest.MonkeyPatch
):
    async def page_recipe(url: str, *args) -> tuple[RecipeDraft, bool] | None:
        return RecipeDraft(name="Kuchen", image="pagekey"), False

    monkeypatch.setattr(recognize, "read_page_recipe", page_recipe)
    helper(with_cover(pin_handler(PIN_PAGE)))
    draft = post_pin(api_client, unique_user)
    assert (draft["status"], draft["originalFiles"]) == ("ready", [])
    assert not draft_dir(draft["id"]).exists()


# --- the stages ---


def test_a_video_with_sound_goes_through_the_stages_and_clears_them(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, with_whisper, monkeypatch: pytest.MonkeyPatch
):
    fake_ai("recipe.json")
    helper(caption_handler(NO_RECIPE_CAPTION))
    steps: list[tuple[str, object, object]] = []
    real = recognize.set_stage

    def spy(session, draft_id, stage, until=None):
        steps.append((stage, until, get_utc_now()))
        real(session, draft_id, stage, until)

    monkeypatch.setattr(recognize, "set_stage", spy)
    draft = post_reel(api_client, unique_user)
    assert [step[0] for step in steps] == ["fetching", "sound", "transcribing", "recipe"]
    assert steps[0][1] is None and steps[1][1] is None and steps[3][1] is None
    _, until, started = steps[2]
    expected = 30 * get_kh_settings().whisper_seconds_per_minute / 60  # the helper says 30 seconds of sound
    assert abs((until - started).total_seconds() - expected) < 5  # type: ignore[operator]
    assert (draft["status"], draft["stage"], draft["stageSince"], draft["stageUntil"]) == ("ready", None, None, None)


def test_a_link_to_a_page_goes_from_fetching_to_recipe(
    api_client: TestClient, unique_user: TestUser, fake_ai, fake_page, monkeypatch: pytest.MonkeyPatch
):
    fake_ai("recipe.json")
    fake_page(None)
    stages: list[str] = []
    real = recognize.set_stage

    def spy(session, draft_id, stage, until=None):
        stages.append(stage)
        real(session, draft_id, stage, until)

    monkeypatch.setattr(recognize, "set_stage", spy)
    response = post_draft(api_client, unique_user, data={"url": "https://example.org/kuchen"})
    assert get_draft(api_client, unique_user, response.json()["id"]).json()["status"] == "ready"
    assert stages == ["fetching", "recipe"]


def test_a_failed_draft_has_no_stage_either(api_client: TestClient, unique_user: TestUser, fake_ai, helper):
    fake_ai("recipe.json")
    helper(lambda request: httpx.Response(503))
    draft = post_reel(api_client, unique_user)
    assert (draft["status"], draft["stage"], draft["stageUntil"]) == ("failed", None, None)


def test_the_remaining_time_rests_on_the_setting_and_is_unknown_without_a_length():
    settings = KhSettings(whisper_seconds_per_minute=60)
    assert whisper.transcription_end(None, settings) is None
    assert 119 < (whisper.transcription_end(120, settings) - get_utc_now()).total_seconds() <= 120  # type: ignore[operator]


# --- the language of the sound, silence, stand-in titles ---


def test_the_sound_language_is_the_captions_then_the_recipe_language_then_german():
    english = "Ingredients:\n- 2 eggs\nMethod:\n1. Mix."
    assert recognize.sound_language(english, None) == "en"
    assert recognize.sound_language("Zutaten:\n200 g Mehl", None) == "de"
    assert recognize.sound_language("Kuchen", None) == "de"
    assert recognize.sound_language("Kuchen", "English") == "en"
    assert recognize.sound_language("Zutaten:\n200 g Mehl", "English") == "de"  # the caption wins
    assert recognize.sound_language("Kuchen", "French") == "de"


@pytest.mark.parametrize(
    ("transcript", "silence"),
    [("You", True), ("Thanks for watching guys!", True), ("Thank you.", True), ("", True),
     ("Untertitel im Auftrag des ZDF, 2020", False), ("Untertitel im Auftrag des ZDF", True),
     ("eins zwei drei vier", True), (TRANSCRIPT, False)],
)  # fmt: skip
def test_music_phrases_and_very_short_transcripts_are_silence(transcript: str, silence: bool):
    assert recognize.is_silence(transcript) is silence


def test_an_invented_transcript_is_dropped_and_the_language_is_passed(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper, with_whisper, monkeypatch: pytest.MonkeyPatch
):
    calls = fake_ai("recipe.json")
    helper(caption_handler(INGREDIENTS_ONLY))
    languages: list[str | None] = []

    async def music(*args, language=None, **kwargs) -> str:
        languages.append(language)
        return "Thanks for watching guys!"

    monkeypatch.setattr(recognize, "transcribe", music)
    assert post_reel(api_client, unique_user)["status"] == "ready"
    assert languages == ["de"]
    assert calls == [{"content": f"Omas Kuchen\n\n{INGREDIENTS_ONLY}", "translate_language": None}]


@pytest.mark.parametrize(
    ("title", "description", "kept"),
    [("Video by ankerkraut", "Kuchen", False), ("Photo by x", "Kuchen", False), ("Post by x", "Kuchen", False),
     ("Reel by x", "Kuchen", False), ("Video von ankerkraut", "Kuchen", False), ("Beitrag von x", "Kuchen", False),
     ("Omas Kuchen", "Mehl", True), ("Backe Kuchen mit...", "Backe Kuchen mit Mehl und Eiern", False),
     ("Backe Kuchen mit…", "Backe Kuchen mit Mehl und Eiern", False), ("Kuchen", "Backe Kuchen mit Mehl", True),
     ("Videobearbeitung", "Kuchen", True)],
)  # fmt: skip
def test_a_stand_in_title_is_left_out(title: str, description: str, kept: bool):
    assert recognize.useful_title(title, description) == (title if kept else "")


def test_a_stand_in_title_does_not_become_the_recipe_name(
    api_client: TestClient, unique_user: TestUser, fake_ai, helper
):
    calls = fake_ai("recipe.json")
    helper(
        lambda request: httpx.Response(
            200, json={"title": "Video by ankerkraut", "description": NO_RECIPE_CAPTION, "uploader": "a"}
        )
    )
    assert post_reel(api_client, unique_user)["status"] == "ready"
    assert calls == [{"content": NO_RECIPE_CAPTION, "translate_language": None}]


# --- together with the YouTube API (D111) ---


@pytest.mark.parametrize(("api_description", "helper_asked"), [(NO_RECIPE_CAPTION, True), (RECIPE_CAPTION, False)])
def test_a_youtube_description_without_recipe_goes_on_to_the_helper_and_its_sound(
    api_client: TestClient,
    unique_user: TestUser,
    fake_ai,
    helper,
    with_whisper,
    monkeypatch,
    api_description: str,
    helper_asked: bool,
):
    fake_ai("recipe.json")
    seen = helper(caption_handler(RECIPE_CAPTION))
    snippet = {"title": "Omas Kuchen", "description": api_description}
    answer = httpx.Response(200, json={"items": [{"snippet": snippet}]})
    monkeypatch.setattr(get_kh_settings(), "youtube_api_key", "test-youtube-key")
    monkeypatch.setattr(youtube, "TRANSPORT", httpx.MockTransport(lambda request: answer))
    response = post_draft(api_client, unique_user, data={"url": "https://youtu.be/abcdefghijk"})
    draft = get_draft(api_client, unique_user, response.json()["id"]).json()
    assert draft["status"] == "ready"
    assert ("/api/fetch" in [request.url.path for request in seen]) is helper_asked
