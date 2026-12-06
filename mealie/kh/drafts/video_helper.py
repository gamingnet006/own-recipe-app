"""KH: the optional own video helper (D103): asks the one service in KH_VIDEO_HELPER_URL (with its token) for a video
link's description and, when wanted, its sound. Kochheft downloads nothing from the platforms itself; the helper is
the user's own project and its interface is in docs/kh/README.md."""

import re
from typing import Any

import httpx
from pydantic import UUID4, BaseModel

from mealie.core.root_logger import get_logger
from mealie.kh.amounts.parse import has_amount
from mealie.kh.drafts.schemas import DraftError
from mealie.kh.drafts.whisper import CHUNK, media_writer
from mealie.kh.features.settings import KhSettings

logger = get_logger()

MIN_INGREDIENT_LINES = 2  # a description with this many ingredient lines is taken for a recipe
INLINE_BULLETS = re.compile(r"[•·▪◦‣]")  # captions often put a whole list on one line, split by bullets
STEP_LINE = re.compile(r"^\s*\d+\s*[.)]", re.MULTILINE)  # "1. Nudelwasser ...", "2) ..."
STEP_HEADINGS = ("zubereitung", "anleitung", "so geht", "instructions", "method", "directions", "steps")
AUDIO_PATH_PREFIX = "/api/audio/"  # the only place the helper may point the sound download to
IMAGE_PATH_PREFIX = "/api/image/"  # the only place it may point the cover image download to
MAX_COVER_MB = 5  # a post's cover image is a thumbnail; anything larger is not taken
# The helper itself needs time to fetch the post; its answer with the sound takes longer (it cuts the audio)
METADATA_TIMEOUT = httpx.Timeout(connect=10, read=150, write=30, pool=10)
AUDIO_TIMEOUT = httpx.Timeout(connect=10, read=330, write=30, pool=10)
TRANSPORT: httpx.AsyncBaseTransport | None = None  # tests replace the network with a fake


class VideoHelperError(Exception):
    """The video helper could not deliver; CODE is what the intake shows."""

    def __init__(self, code: DraftError):
        super().__init__(code)
        self.code = code


class HelperAnswer(BaseModel):
    """The fixed shape of the helper's answer; anything else it adds is ignored."""

    title: str | None = None
    description: str | None = None
    uploader: str | None = None
    duration: float | None = None
    source_url: str | None = None
    audio_url: str | None = None
    recipe_url: str | None = None  # the original recipe page a Pinterest pin links to
    image_url: str | None = None  # one-time download path of the post's cover image


def _client(settings: KhSettings, timeout: httpx.Timeout) -> httpx.AsyncClient:
    """A client that only ever talks to the helper's address, with the token."""
    return httpx.AsyncClient(
        base_url=settings.video_helper_url or "",
        headers={"Authorization": f"Bearer {settings.video_helper_token}"},
        transport=TRANSPORT,
        timeout=timeout,
    )


def _failed(status: int, body: str) -> VideoHelperError:
    """The error for a helper answer that is no success; its own text goes to the log only."""
    logger.info(f"KH: video helper answered {status}: {body[:200]}")
    return VideoHelperError(DraftError.video_helper_failed)


async def fetch_post(url: str, settings: KhSettings, audio: bool = False) -> dict[str, Any]:
    """The helper's answer for a video link (title, description, ...; with AUDIO also the sound's download path).
    The description is cut at the draft text limit. Raises VideoHelperError."""
    try:
        async with _client(settings, AUDIO_TIMEOUT if audio else METADATA_TIMEOUT) as client:
            response = await client.post("/api/fetch", json={"url": url, "audio": audio})
        if not response.is_success:
            raise _failed(response.status_code, response.text)
        answer = HelperAnswer.model_validate(response.json())
    except httpx.TransportError as error:  # includes timeouts
        raise VideoHelperError(DraftError.video_helper_unreachable) from error
    except ValueError as error:  # no JSON, or not the fixed shape
        raise VideoHelperError(DraftError.video_helper_failed) from error
    if answer.description:
        answer.description = answer.description[: settings.draft_max_text]
    if audio and not (answer.audio_url or "").startswith(AUDIO_PATH_PREFIX):
        raise VideoHelperError(DraftError.video_helper_failed)  # a download path elsewhere is never followed
    return answer.model_dump()


async def download_audio(draft_id: UUID4 | str, audio_url: str, settings: KhSettings) -> None:
    """Streams the sound at AUDIO_URL (a path on the helper) into the draft's recording file, up to the media limit.
    Raises VideoHelperError."""
    if not audio_url.startswith(AUDIO_PATH_PREFIX) or ".." in audio_url:
        raise VideoHelperError(DraftError.video_helper_failed)
    try:
        async with _client(settings, AUDIO_TIMEOUT) as client, client.stream("GET", audio_url) as response:
            if not response.is_success:
                await response.aread()
                raise _failed(response.status_code, response.text)
            with media_writer(draft_id, settings.draft_max_media_mb) as write:
                async for chunk in response.aiter_bytes(CHUNK):
                    write(chunk)
    except httpx.TransportError as error:
        raise VideoHelperError(DraftError.video_helper_unreachable) from error
    except ValueError as error:  # the sound is larger than the media limit
        raise VideoHelperError(DraftError.video_helper_failed) from error


async def download_image(image_url: str, settings: KhSettings) -> bytes:
    """The cover image at IMAGE_URL (a path on the helper), at most MAX_COVER_MB. Raises VideoHelperError."""
    if not image_url.startswith(IMAGE_PATH_PREFIX) or ".." in image_url:
        raise VideoHelperError(DraftError.video_helper_failed)
    limit = MAX_COVER_MB * CHUNK
    data = bytearray()
    try:
        async with _client(settings, METADATA_TIMEOUT) as client, client.stream("GET", image_url) as response:
            if not response.is_success:
                await response.aread()
                raise _failed(response.status_code, response.text)
            if not response.headers.get("content-type", "").startswith("image/"):
                raise VideoHelperError(DraftError.video_helper_failed)
            async for chunk in response.aiter_bytes(CHUNK):
                data += chunk
                if len(data) > limit:
                    raise VideoHelperError(DraftError.video_helper_failed)
    except httpx.TransportError as error:
        raise VideoHelperError(DraftError.video_helper_unreachable) from error
    return bytes(data)


def has_full_recipe(text: str) -> bool:
    """Whether TEXT has at least MIN_INGREDIENT_LINES lines (or bullet items) that start like an ingredient
    ("200 g Mehl") and also visible steps; a description with only the ingredients leaves the steps to the sound."""
    items = [item.strip() for line in text.splitlines() for item in INLINE_BULLETS.split(line)]
    amounts = sum(has_amount(item) for item in items)
    steps = STEP_LINE.search(text) or any(word in text.lower() for word in STEP_HEADINGS)
    return amounts >= MIN_INGREDIENT_LINES and bool(steps)
