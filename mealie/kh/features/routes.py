"""KH: tells the frontend which hidden Mealie parts are switched on (GET /api/kh/features)."""

from datetime import UTC, datetime

from fastapi import APIRouter

from mealie.core.config import get_app_dirs, get_app_settings
from mealie.kh.drafts.youtube import youtube_on
from mealie.kh.features.settings import get_kh_settings
from mealie.kh.system.address import read_state, recent_change
from mealie.schema._mealie import MealieModel

router = APIRouter(prefix="/features")


class KhFeatures(MealieModel):
    """The switches the frontend needs, sent in camelCase like every Mealie answer."""

    share_links: bool
    notice_poll_minutes: int  # how often the bell asks for new notices (D39)
    source_url: str  # where the source of this fork can be read (AGPL), shown on the About page
    media: bool  # own audio and video files are accepted, because a Whisper server is set (P7.3)
    video_helper: bool  # video links are read by the user's own helper, because it is set up (D103)
    youtube: bool  # YouTube links are read through the YouTube API with the user's own key (D111)
    profile: str  # leicht, normal, stark or lokal (P7.4)
    # ready-made shortcuts to add per UI language ("de-DE", "en-US"): clock (D42), import (D68) and siri (D68), each
    # null while not configured
    shortcut_urls: dict[str, dict[str, str | None]]
    email_ready: bool  # Mealie can send mail, so reset and welcome links work (D53)
    draft_max_text: int  # longest recipe text one draft takes; a text shared into the app is cut here (D57)
    base_url: str | None  # the address Mealie's BASE_URL names, None while it is still the default (D83)
    address_changed_at: str | None  # when the address last changed, while that is under 60 days ago (D85)


@router.get("", response_model=KhFeatures)
def get_features() -> KhFeatures:
    """Public, because the frontend loads it before anyone logs in; the switches hold no secrets."""
    settings, app_settings = get_kh_settings(), get_app_settings()
    changed = read_state(get_app_dirs().DATA_DIR)
    return KhFeatures(
        share_links=settings.share_links,
        notice_poll_minutes=settings.notice_poll_minutes,
        source_url=settings.source_url,
        media=bool(settings.whisper_url),
        video_helper=settings.video_helper_on,
        youtube=youtube_on(settings),
        profile=settings.profile,
        shortcut_urls=settings.shortcut_urls(),
        email_ready=app_settings.SMTP_ENABLE,
        draft_max_text=settings.draft_max_text,
        base_url=None if app_settings.is_default_base_url else app_settings.BASE_URL,
        address_changed_at=changed.changed_at if changed and recent_change(changed, datetime.now(UTC)) else None,
    )
