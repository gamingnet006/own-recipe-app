"""KH: a YouTube link's title and description through the official YouTube Data API v3 (D111), with the user's own key
in KH_YOUTUBE_API_KEY. Only those two texts are asked for; Kochheft downloads no video and no sound. Any failure
leaves the draft as it was, so the other ways (video helper, typing the text) still work."""

import re
from urllib.parse import parse_qs, urlparse

import httpx
from pydantic import BaseModel, ValidationError

from mealie.core.root_logger import get_logger
from mealie.kh.features.settings import KhSettings

logger = get_logger()

API_URL = "https://www.googleapis.com/youtube/v3/videos"  # the only address this module talks to
TIMEOUT = httpx.Timeout(15)
MAX_ANSWER_BYTES = 200_000  # one video's snippet; a description has at most 5000 characters
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
PATH_KINDS = ("shorts", "live", "embed")  # youtube.com/shorts/<id> and the like
TRANSPORT: httpx.AsyncBaseTransport | None = None  # tests replace the network with a fake


class _Snippet(BaseModel):
    title: str = ""
    description: str = ""


class _Video(BaseModel):
    snippet: _Snippet


class _Answer(BaseModel):
    """The fixed shape of the answer; anything else in it is ignored."""

    items: list[_Video] = []


def video_id(url: str) -> str | None:
    """The video's id in a YouTube link (watch?v=, youtu.be/, shorts/, live/, embed/), else None."""
    try:
        parts = urlparse(url.strip() if "//" in url else f"//{url.strip()}")
    except ValueError:
        return None
    host = (parts.hostname or "").lower().removeprefix("www.").removeprefix("m.")
    path = [part for part in parts.path.split("/") if part]
    found = None
    if host == "youtu.be" and path:
        found = path[0]
    elif host in ("youtube.com", "music.youtube.com"):
        if path == ["watch"]:
            found = (parse_qs(parts.query).get("v") or [""])[0]
        elif len(path) >= 2 and path[0] in PATH_KINDS:
            found = path[1]
    return found if found and VIDEO_ID.fullmatch(found) else None


def youtube_on(settings: KhSettings) -> bool:
    """Whether YouTube links are read through the API: a key is set and the profile does not keep everything in the
    house ("lokal", P7.4)."""
    return bool(settings.youtube_api_key) and settings.profile != "lokal"


async def youtube_text(url: str, settings: KhSettings) -> str | None:
    """The video's title and description as one text, or None when the link is no YouTube video, the API is off, or
    the API does not deliver (the reason goes to the log, never the key)."""
    found = video_id(url)
    if not found or not youtube_on(settings):
        return None
    try:
        async with httpx.AsyncClient(transport=TRANSPORT, timeout=TIMEOUT) as client:
            response = await client.get(
                API_URL,
                params={"part": "snippet", "id": found, "fields": "items(snippet(title,description))"},
                headers={"X-Goog-Api-Key": settings.youtube_api_key or ""},  # not in the address, so not in any log
            )
        if not response.is_success:
            logger.info(f"KH: YouTube API answered {response.status_code}: {response.text[:200]}")
            return None
        if len(response.content) > MAX_ANSWER_BYTES:
            logger.info("KH: YouTube API answer too large, ignored")
            return None
        answer = _Answer.model_validate_json(response.content)
    except (httpx.HTTPError, ValidationError) as error:
        logger.info(f"KH: YouTube API not readable: {type(error).__name__}")
        return None
    if not answer.items:  # unknown, private or removed video
        logger.info(f"KH: YouTube API knows no video {found}")
        return None
    snippet = answer.items[0].snippet
    text = "\n\n".join(part.strip() for part in (snippet.title, snippet.description) if part.strip())
    return text or None
