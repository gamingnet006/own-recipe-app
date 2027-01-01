"""KH: recognizing a draft in the background (phase 2): Mealie's web page reader for links, Mealie's AI for
text, images and links without recipe data. Runs after the response, with its own database session."""

import asyncio
import re
import weakref
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import datetime
from functools import partial
from typing import Any

import sqlalchemy as sa
from fastapi import HTTPException
from pydantic import UUID4, ValidationError
from sqlalchemy.orm import Session

from mealie.core.exceptions import RateLimitError
from mealie.core.root_logger import get_logger
from mealie.db.db_setup import session_context
from mealie.db.models._model_utils.datetime import get_utc_now
from mealie.kh.ai.chain import used_providers
from mealie.kh.ai.errors import AIUnavailableError
from mealie.kh.ai.local import stays_home
from mealie.kh.amounts.plausibility import plausibility_warnings
from mealie.kh.amounts.schemas import DraftAmounts
from mealie.kh.amounts.service import read_amounts
from mealie.kh.drafts.caption import caption_language, parse_caption, read_clean_caption
from mealie.kh.drafts.dishes import ask_dishes, capped, is_split, split_by_rules, split_draft
from mealie.kh.drafts.duplicates import candidates, find_duplicates, normalize_url
from mealie.kh.drafts.files import original_path, prepare_original, remove_draft_dir, store_original
from mealie.kh.drafts.models import KhDraft
from mealie.kh.drafts.repository import drafts_repo
from mealie.kh.drafts.schemas import (
    KEPT_HINTS,
    DraftError,
    DraftOut,
    DraftSource,
    DraftStage,
    DraftStatus,
    DraftWarning,
)
from mealie.kh.drafts.text_format import parse_kochheft_text
from mealie.kh.drafts.thermomix import plain_symbols
from mealie.kh.drafts.translate import in_recipe_language
from mealie.kh.drafts.video import is_helper_link, is_video_link, recipe_link
from mealie.kh.drafts.video_helper import (
    MAX_COVER_MB,
    VideoHelperError,
    download_audio,
    download_image,
    fetch_post,
    has_full_recipe,
)
from mealie.kh.drafts.waiting import WAIT_CODES, resume_time
from mealie.kh.drafts.whisper import WhisperError, media_path, transcribe, transcription_end
from mealie.kh.drafts.youtube import youtube_text
from mealie.kh.features.settings import KhSettings, get_kh_settings
from mealie.kh.i18n.locale import person_locale, recipe_language
from mealie.kh.i18n.messages import MESSAGES, say
from mealie.kh.notifications.events import notify_draft_ready
from mealie.kh.tags.suggest import add_rule_tags
from mealie.lang.providers import Translator
from mealie.pkgs.safehttp import resilient_fetch
from mealie.pkgs.safehttp.transport import InvalidDomainError
from mealie.repos.all_repositories import get_repositories
from mealie.repos.repository_factory import AllRepositories
from mealie.schema.group.ai_providers import AIProviderOut
from mealie.schema.household.household import HouseholdOut
from mealie.schema.recipe.recipe import RecipeDraft
from mealie.schema.recipe.recipe_notes import RecipeNote
from mealie.schema.user.user import PrivateUser
from mealie.services.openai.openai import OpenAINotEnabledException, OpenAIService
from mealie.services.recipe.ai_recipe_service import AIProviderNotEnabledError, AIRecipeService
from mealie.services.recipe.import_workflow.exceptions import NoRecipeDataError
from mealie.services.scraper.recipe_scraper import RecipeScraper
from mealie.services.scraper.scraper import finalize_scraped_recipe
from mealie.services.scraper.scraper_strategies import RecipeScraperPackage

logger = get_logger()

NO_AI = (OpenAINotEnabledException, AIProviderNotEnabledError)
TRUNCATED_NOTE = "\n[... transcript cut here: it was longer than the limit]"  # visible in the review
DEFAULT_SERVINGS = 4  # a recipe without any yield still needs one (nutrition divides by it); 4 can be scaled down
SOUND_LANGUAGES = {"German": "de", "English": "en"}  # KH_RECIPE_LANGUAGE names -> Whisper codes
DEFAULT_SOUND_LANGUAGE = "de"
MIN_TRANSCRIPT_WORDS = 5  # fewer words are what Whisper invents on music
# what Whisper invents on silence or music, lowercase without end punctuation
SILENCE_PHRASES = (
    "you",
    "thank you",
    "thanks for watching",
    "thanks for watching guys",
    "thank you for watching",
    "untertitel der amara.org-community",
    "untertitel im auftrag des zdf",
    "vielen dank fürs zuschauen",
    "bis zum nächsten mal",
)
# the helper's stand-in titles: Instagram's "Video by <account>" and the like
PLACEHOLDER_TITLE = re.compile(r"^(?:(?:video|photo|post|reel) by|(?:video|foto|beitrag|reel) von)\s+\S", re.IGNORECASE)
CUT_MARK = re.compile(r"\s*(?:\.{3}|…)\s*$")  # TikTok cuts its title out of the description with this


class VideoLinkError(Exception):
    """A draft's link points at a video site, which Kochheft does not fetch."""


def causes(ex: BaseException) -> list[BaseException]:
    """The exception and the ones it was raised from, as Mealie wraps errors it passes on."""
    chain: list[BaseException] = []
    current: BaseException | None = ex
    while current is not None and current not in chain:
        chain.append(current)
        current = current.__cause__
    return chain


def error_code(ex: Exception) -> DraftError:
    """Turns an exception from recognizing into the code the review shows."""
    if isinstance(ex, RateLimitError):
        return DraftError.quota_exceeded
    if any(isinstance(cause, AIUnavailableError) for cause in causes(ex)):
        return DraftError.ai_unavailable
    if isinstance(ex, NO_AI):
        return DraftError.ai_not_configured
    if isinstance(ex, NoRecipeDataError) or (isinstance(ex, HTTPException) and ex.status_code == 400):
        return DraftError.no_recipe_data
    if isinstance(ex, WhisperError | VideoHelperError):
        return ex.code
    if isinstance(ex, VideoLinkError):
        return DraftError.video_link
    if isinstance(ex, InvalidDomainError):
        return DraftError.address_blocked
    if isinstance(ex, ValidationError):
        return DraftError.invalid_result
    return DraftError.unknown


def set_fields(session: Session, draft_id: UUID4, **values: Any) -> None:
    """Changes a draft's columns directly; values must already be JSON-safe for the JSON columns."""
    session.execute(sa.update(KhDraft).where(KhDraft.id == draft_id).values(**values))
    session.commit()


NO_STAGE = {"stage": None, "stage_since": None, "stage_until": None}  # a draft that is not being recognized


def set_stage(session: Session, draft_id: UUID4, stage: DraftStage, until: datetime | None = None) -> None:
    """Notes that the draft is now in STAGE, which ends at UNTIL when that can be predicted (progress bar)."""
    set_fields(session, draft_id, stage=stage, stage_since=get_utc_now(), stage_until=until)


def finish(session: Session, draft_id: UUID4, **values: Any) -> None:
    """Writes the end of a recognition only while the draft is still working, so a stale duplicate job
    cannot overwrite what another job or the interruption check already decided. The stage ends with it."""
    session.execute(
        sa.update(KhDraft)
        .where(KhDraft.id == draft_id, KhDraft.status == DraftStatus.working)
        .values(**NO_STAGE, **values)
    )
    session.commit()


def ai_providers_used(repos: AllRepositories, *, images: bool) -> list[AIProviderOut]:
    """The providers that read the draft: those of the priority list that answered, in order (D39), else the one
    Mealie's AI picks for it."""
    answered = used_providers.get() or []
    if answered:
        return answered
    ai = OpenAIService(repos)
    provider = ai.image_provider if images else ai.default_provider
    return [provider] if provider else []


def ai_model_used(repos: AllRepositories, *, images: bool) -> str | None:
    """Name and model of the providers that read the draft, as "<name> (<model>)", several joined by commas."""
    return ", ".join(f"{p.name} ({p.model})" for p in ai_providers_used(repos, images=images)) or None


def read_by_rules(draft: DraftOut, used_ai: bool) -> bool:
    """Whether the caption reader made the draft's recipe: a text read without AI that is not Kochheft's own format."""
    text = draft.source_text if draft.source_type == DraftSource.text else None
    return not used_ai and bool(text) and parse_kochheft_text(text or "") is None


def heartbeat(session: Session, draft_id: UUID4) -> Callable[[str], Awaitable[None]]:
    """A progress callback for the AI workflow that refreshes the draft's update time before every step, so a
    recognition of several slow AI calls is not taken for an interrupted one by the stale check."""

    async def beat(_step: str) -> None:
        set_fields(session, draft_id, update_at=get_utc_now())

    return beat


async def read_page_recipe(url: str, ai: AIRecipeService) -> tuple[RecipeDraft, bool] | None:
    """The recipe a page carries as structured data, in the recipe language, and whether the AI translated it (D113);
    None without such data. Only that strategy runs: Mealie's default list would ask the AI itself (unlabelled, and
    again below) or accept an OpenGraph stub as a recipe. The page is fetched here, so its language can be read too
    (no second try through FlareSolverr, which Kochheft does not set up)."""
    fetched = await resilient_fetch(url)
    if not fetched or not fetched.text:
        return None
    recipe, _ = await RecipeScraper(ai.repos, ai.translator, scrapers=[RecipeScraperPackage]).scrape(url, fetched.text)
    if not recipe:
        return None
    for step in recipe.recipe_instructions or []:
        step.text = plain_symbols(step.text)
    translated = await in_recipe_language(recipe, fetched.text, ai)
    return await finalize_scraped_recipe(translated or recipe, ai.translator), translated is not None


def same_language(text: str) -> bool:
    """Whether TEXT needs no translation: no recipe language is set, or the text is already in it."""
    language = recipe_language()
    return not language or caption_language(text) == language


def rule_recipe(text: str, rules_first: bool) -> RecipeDraft | None:
    """TEXT read without AI, or None: Kochheft's own export format (D62), or a clean caption (D106) when RULES_FIRST and
    no translation is wanted; prose, spoken words and anything less clean go to the AI."""
    own = parse_kochheft_text(text)
    if own:
        return own
    return read_clean_caption(text) if rules_first and same_language(text) and not has_sound(text) else None


async def dish_texts(text: str, repos: AllRepositories, *, rules_first: bool) -> list[str]:
    """The texts of the separate dishes in TEXT (D110), [] for one dish: repeated blocks by rule, else the AI's answer
    when the text goes to the AI anyway."""
    parts = split_by_rules(text)
    if not parts and not rule_recipe(text, rules_first):
        parts = await ask_dishes(text, OpenAIService(repos))
    return capped(parts, get_kh_settings().draft_max_dishes) if parts else []


async def build(
    draft: DraftOut,
    ai: AIRecipeService,
    repos: AllRepositories,
    translator: Translator,
    on_progress: Callable[[str], Awaitable[None]] | None = None,
    on_stage: Callable[[DraftStage], None] = lambda stage: None,
    *,
    rules_first: bool = True,
) -> tuple[RecipeDraft, bool]:
    """Recognizes the draft's source without saving a recipe; returns the recipe and whether the AI was used.
    What the AI reads comes out in the recipe language; a page's own recipe data stays as the page wrote it.
    RULES_FIRST: a cleanly structured text needs no AI (D106); off for "Mit KI neu lesen"."""
    language = recipe_language()
    if draft.source_type == DraftSource.link:
        url = draft.source_url or ""  # always set for links: create() refuses a link draft without one
        if is_video_link(url):  # drafts from before D5 may still hold one; they are never fetched
            raise VideoLinkError(url)
        on_stage(DraftStage.fetching)
        if page := await read_page_recipe(url, ai):
            return page
        on_stage(DraftStage.recipe)
        try:
            return await ai.build_recipe(url=url, translate_language=language, on_progress=on_progress), True
        except NO_AI as ex:
            raise NoRecipeDataError() from ex  # no recipe data on the page and no AI to read it
    on_stage(DraftStage.recipe)
    if draft.source_type == DraftSource.text:
        # Kochheft's own export format and a clean caption need no AI; a structured description (headings, amounts,
        # steps) is the fallback when the AI is not set up or cannot answer
        text = draft.source_text or ""
        found = rule_recipe(text, rules_first)
        if found:
            return await finalize_scraped_recipe(found, translator), False
        fallback = parse_caption(text) if same_language(text) else None  # stands in when no AI answers
        try:
            return await ai.build_recipe(
                content=draft.source_text, translate_language=language, on_progress=on_progress
            ), True
        except Exception as ex:
            if fallback and error_code(ex) in (DraftError.ai_not_configured, *WAIT_CODES):
                return await finalize_scraped_recipe(fallback, translator), False  # no AI now: do not wait for it
            raise
    images = [original_path(draft.id, name) for name in draft.original_files]
    # the text that came with the photos (a shared note) is read together with them
    return await ai.build_recipe(
        content=draft.source_text, images=images, translate_language=language, on_progress=on_progress
    ), True


def cap_text(text: str) -> str:
    """TEXT cut with a note when it is over the draft text limit."""
    limit = get_kh_settings().draft_max_text
    return text if len(text) <= limit else text[: limit - len(TRUNCATED_NOTE)] + TRUNCATED_NOTE


async def transcribe_recording(draft: DraftOut, session: Session) -> DraftOut:
    """A draft that waits for the transcript of its recording gets it as its text, and the recording is deleted.
    Whisper is told the language of the person who recorded it. An empty transcript counts as no recipe found; one over
    the text limit is cut with a note."""
    set_fields(session, draft.id, status=DraftStatus.working)  # restarts the interruption clock for a long wait
    set_stage(session, draft.id, DraftStage.transcribing)  # the recording's length is not known cheaply
    language = person_locale(session, draft.user_id, None)[:2]
    text = (await transcribe(draft.id, draft.source_note or "recording", get_kh_settings(), language)).strip()
    if not text:
        raise NoRecipeDataError()
    text = cap_text(text)
    set_fields(session, draft.id, source_text=text)
    media_path(draft.id).unlink(missing_ok=True)  # a duplicate job may have removed it already
    return draft.model_copy(update={"source_text": text})


def video_helper_link(draft: DraftOut) -> bool:
    """Whether the draft is a link to a site (video or Pinterest) that the video helper is set up to read."""
    return (
        draft.source_type == DraftSource.link
        and get_kh_settings().video_helper_on
        and is_helper_link(draft.source_url or "")
    )


async def keep_helper_cover(draft: DraftOut, image_url: str | None, session: Session) -> DraftOut:
    """Stores the post's cover image the helper offers as the draft's first original, which becomes the recipe's image
    when the draft is approved. A missing or failing image never fails the draft."""
    if not image_url:
        return draft
    try:
        image = prepare_original(await download_image(image_url, get_kh_settings()), MAX_COVER_MB)
        name = store_original(draft.id, 1, image)
    except (VideoHelperError, ValueError, OSError) as error:
        logger.info(f"KH: no cover image for draft {draft.id}: {error}")
        return draft
    set_fields(session, draft.id, original_files=[name])
    return draft.model_copy(update={"original_files": [name]})


def to_page(draft: DraftOut, page: str) -> DraftOut:
    """A post's draft as a link draft to the recipe PAGE the post led to. The page is stored as the source once it is
    read: until then a retry starts at the post again, so its cover and the way back to it are not lost."""
    return draft.model_copy(update={"source_url": page})


async def described_recipe(text: str, ai: AIRecipeService) -> tuple[str, tuple[RecipeDraft, bool]] | None:
    """The recipe page a post's TEXT links to (D112) and its structured recipe with whether the AI translated it (D113),
    or None. No AI reads the page: an unknown page may hold anything. A page that cannot be read leaves the
    description and the sound."""
    link = recipe_link(text)
    if not link:
        return None
    try:
        found = await read_page_recipe(link, ai)
    except Exception as error:  # a broken, slow or refused page must not cost the post its draft
        logger.info(f"KH: the recipe link {link} could not be read: {error}")
        return None
    return (link, found) if found else None


def drop_cover(draft_id: UUID4, session: Session) -> None:
    """Removes the helper's cover image again, e.g. when the recipe page has its own picture."""
    remove_draft_dir(draft_id)
    set_fields(session, draft_id, original_files=[])


def sound_language(caption: str, language: str | None) -> str:
    """The language Whisper is told: the caption's, else the recipe LANGUAGE, else German. Without one, Whisper invents
    English phrases on music."""
    names = (caption_language(caption), language)
    return next((SOUND_LANGUAGES[name] for name in names if name in SOUND_LANGUAGES), DEFAULT_SOUND_LANGUAGE)


def has_sound(text: str) -> bool:
    """Whether TEXT holds a video's transcript (its heading in any language): Whisper's lines are no recipe lines."""
    return any(heading in text for heading in MESSAGES["sound_heading"].values())


def is_silence(transcript: str) -> bool:
    """Whether TRANSCRIPT is what Whisper makes of music or silence: too short, or a well-known phrase."""
    return len(transcript.split()) < MIN_TRANSCRIPT_WORDS or transcript.lower().strip(" .!?,;:\"'…-") in SILENCE_PHRASES


def useful_title(title: str, description: str) -> str:
    """The helper's TITLE, or "" when it only stands in for one ("Video by account", or the start of the description
    cut short), so the caption's first line can name the recipe."""
    cut = CUT_MARK.sub("", title).strip()
    return "" if PLACEHOLDER_TITLE.match(title) or (cut and description.startswith(cut)) else title


async def sound_to_text(draft: DraftOut, session: Session, settings: KhSettings, url: str, language: str) -> str:
    """The transcript of the video's sound: fetched from the helper, then turned into text by Whisper in LANGUAGE;
    empty when it is only what Whisper invents on music."""
    set_stage(session, draft.id, DraftStage.sound)
    post = await fetch_post(url, settings, audio=True)
    await download_audio(draft.id, post["audio_url"], settings)
    set_stage(session, draft.id, DraftStage.transcribing, transcription_end(post["duration"], settings))
    set_fields(session, draft.id, update_at=get_utc_now())  # restarts the interruption clock for the wait
    try:
        transcript = (await transcribe(draft.id, "video.m4a", settings, language=language)).strip()
        return "" if is_silence(transcript) else transcript
    finally:
        media_path(draft.id).unlink(missing_ok=True)


async def youtube_to_text(
    draft: DraftOut, session: Session, ai: AIRecipeService
) -> tuple[DraftOut, tuple[RecipeDraft, bool] | None] | None:
    """A YouTube link read through the official API (D111) becomes a text draft of the video's title and description,
    or a link draft to the recipe page the description links to, with its recipe (D112). None when the API is off or
    does not deliver, and when the description holds no recipe while the video helper with Whisper could still listen
    to the sound (D103); the helper's way then looks for the recipe page itself."""
    if draft.source_type != DraftSource.link:
        return None
    settings = get_kh_settings()
    text = await youtube_text(draft.source_url or "", settings)
    listens = video_helper_link(draft) and bool(settings.whisper_url)
    if not text or (listens and not has_full_recipe(text)):
        return None
    if found := await described_recipe(text, ai):
        return to_page(draft, found[0]), found[1]
    text = cap_text(text)
    set_fields(session, draft.id, source_type=DraftSource.text, source_text=text)
    return draft.model_copy(update={"source_type": DraftSource.text, "source_text": text}), None


async def video_to_text(
    draft: DraftOut, session: Session, ai: AIRecipeService
) -> tuple[DraftOut, tuple[RecipeDraft, bool] | None]:
    """A helper link draft is read through the helper (D103). A Pinterest pin that links to its recipe page stays a
    link draft, now to that page (it becomes the source); so does a post whose description links a recipe page with
    recipe data, which comes back with it (D112). Otherwise the draft becomes a text draft: the helper's
    title (unless it is a stand-in) and description are the text; for a video link without a recipe in them and with
    Whisper set up, the sound is fetched, transcribed and appended. Nothing at all to read counts as no recipe
    found. The post's cover image is kept as the draft's first original."""
    settings = get_kh_settings()
    url = draft.source_url or ""
    set_stage(session, draft.id, DraftStage.fetching)
    post = await fetch_post(url, settings)
    draft = await keep_helper_cover(draft, post["image_url"], session)
    page = post["recipe_url"] or ""
    if page.startswith(("http://", "https://")) and not is_helper_link(page):  # never a loop through the helper
        return to_page(draft, page), None
    description = post["description"] or ""
    title = useful_title(post["title"] or "", description)
    text = "\n\n".join(part for part in (title, description) if part)
    if found := await described_recipe(text, ai):  # before the sound: the page is quicker and exact
        return to_page(draft, found[0]), found[1]
    if is_video_link(url) and not has_full_recipe(text) and settings.whisper_url:
        sound = await sound_to_text(draft, session, settings, url, sound_language(text, recipe_language()))
        if sound:  # a section of its own, so the AI keeps the description apart and leaves music out
            sound = f"{say('sound_heading', person_locale(session, draft.user_id, None))}\n{sound}"
        text = "\n\n".join(part for part in (text, sound) if part)
    if not text:
        raise NoRecipeDataError()
    text = cap_text(text)
    set_fields(session, draft.id, source_type=DraftSource.text, source_text=text)
    return draft.model_copy(update={"source_type": DraftSource.text, "source_text": text}), None


# One semaphore per event loop (a semaphore must not be shared between loops), rebuilt when the limit changes.
_slots: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, tuple[int, asyncio.Semaphore]] = (
    weakref.WeakKeyDictionary()
)


def queue_beat_seconds() -> float:
    """How often a queued draft refreshes its update time: a third of the stale limit, so waiting never counts as
    an interruption."""
    return get_kh_settings().draft_stale_minutes * 20.0


@asynccontextmanager
async def recognition_slot(draft_id: UUID4) -> AsyncIterator[None]:
    """Waits for one of KH_DRAFT_MAX_PARALLEL recognition slots and frees it afterwards, whatever happens. While it
    waits, the draft stays working and its update time is refreshed, so the stale check leaves it alone."""
    loop, limit = asyncio.get_running_loop(), get_kh_settings().draft_max_parallel
    if loop not in _slots or _slots[loop][0] != limit:
        _slots[loop] = (limit, asyncio.Semaphore(limit))
    semaphore = _slots[loop][1]
    while True:
        try:
            await asyncio.wait_for(semaphore.acquire(), timeout=queue_beat_seconds())
            break
        except TimeoutError:
            with session_context() as session:
                set_fields(session, draft_id, update_at=get_utc_now())
    try:
        yield
    finally:
        semaphore.release()


async def recognize(
    draft_id: UUID4, *, user: PrivateUser, household: HouseholdOut, translator: Translator, with_ai: bool = False
) -> None:
    """Runs after the response: recognizes a working draft (when a slot is free) and stores the result as ready,
    with hints on possible duplicates, or the reason as failed. WITH_AI asks the AI before the rules (D106)."""
    async with recognition_slot(draft_id):
        others = await _recognize(draft_id, user=user, household=household, translator=translator, with_ai=with_ai)
    for other in others:  # the other dishes of the same source (D110), one after the other, each in its own slot
        await recognize(other, user=user, household=household, translator=translator)


async def _recognize(
    draft_id: UUID4, *, user: PrivateUser, household: HouseholdOut, translator: Translator, with_ai: bool
) -> list[UUID4]:
    """The recognition itself, run inside a slot. Returns the drafts split off for the other dishes of the source."""
    with session_context() as session:
        repos = get_repositories(session, group_id=user.group_id, household_id=user.household_id)
        draft = drafts_repo(session, user.group_id, user.household_id).get_one(draft_id)
        if draft is None or draft.status != DraftStatus.working:
            return []
        ai = AIRecipeService(repos, user, household, translator=translator)
        others: list[UUID4] = []
        used_providers.set([])  # the priority list notes each provider that answers (D39)
        from_video = False
        page_recipe: tuple[RecipeDraft, bool] | None = None  # a post's recipe page, read on the way (D112, D113)
        before = draft.source_url
        try:
            if draft.source_type == DraftSource.text and not draft.source_text and media_path(draft_id).exists():
                draft = await transcribe_recording(draft, session)
            elif (read := await youtube_to_text(draft, session, ai)) is not None:
                (draft, page_recipe), from_video = read, True
            elif video_helper_link(draft):
                draft, page_recipe = await video_to_text(draft, session, ai)
                from_video = True
            if draft.source_type == DraftSource.text and draft.source_text and not is_split(draft):
                dishes = await dish_texts(draft.source_text, repos, rules_first=not with_ai)
                if dishes:
                    draft, others = split_draft(session, draft, dishes)
            stage = partial(set_stage, session, draft_id)
            if page_recipe:
                recipe, used_ai = page_recipe
            else:
                recipe, used_ai = await build(
                    draft, ai, repos, translator, heartbeat(session, draft_id), stage, rules_first=not with_ai
                )
            if draft.source_url and not recipe.org_url:
                recipe.org_url = draft.source_url  # a text that came from or with a link keeps the link as its source
            post_link = before if from_video and draft.source_url != before else None  # it led to its recipe page
            if post_link:
                kind = "video_note_title" if is_video_link(post_link) else "pin_note_title"
                title = say(kind, person_locale(session, user.id, None))
                recipe.notes.append(RecipeNote(title=title, text=post_link))  # keeps the way to the post
                if recipe.image:  # the page has its own picture
                    drop_cover(draft_id, session)
            add_rule_tags(recipe, repos.tags.get_all())  # tags from the rules, only the group's existing ones
            amounts = read_amounts(repos, recipe)  # German amounts, without AI (D39); "Für 12 Muffins." sets servings
            servings_guessed = not recipe.recipe_servings and not recipe.recipe_yield_quantity
            if servings_guessed:
                recipe.recipe_servings = recipe.recipe_yield_quantity = DEFAULT_SERVINGS
            recognized = recipe.model_dump(mode="json", by_alias=True)
            found = DraftAmounts(extras=amounts.extras, step_amounts=amounts.links)
            recognized["khAmounts"] = found.model_dump(mode="json", by_alias=True)
            # the dishes of one source share its link, so only title and ingredients tell a duplicate (D110)
            link = None if is_split(draft) else draft.source_url
            warnings = [warning for warning in draft.warnings if warning.kind in KEPT_HINTS]
            warnings += find_duplicates(recognized, link, candidates(repos, draft_id), get_kh_settings())
            source = draft.source_text if draft.source_type == DraftSource.text else None
            warnings += plausibility_warnings(recipe, amounts, source)  # what looks wrong (D39)
            if not any(step.text.strip() for step in recipe.recipe_instructions or []):
                warnings.append(DraftWarning(kind="no_steps", name=""))
            if servings_guessed:
                warnings.append(DraftWarning(kind="servings_guessed", name=""))
            if read_by_rules(draft, used_ai) and ai_model_used(repos, images=False):  # D106: offer the AI's reading
                warnings.append(DraftWarning(kind="read_without_ai", name=""))
        except Exception as ex:
            session.rollback()  # on Postgres a failed statement aborts the transaction the failure is written in
            code = error_code(ex)
            if code == DraftError.unknown:
                logger.exception(f"KH: recognizing draft {draft_id} failed")
            else:
                logger.info(f"KH: recognizing draft {draft_id} failed: {code}")
            if code in WAIT_CODES:  # D98: no quota left anywhere, so it goes on by itself once a provider is free
                retry_at = resume_time(session, draft.group_id, get_utc_now())
                finish(session, draft_id, status=DraftStatus.waiting, error=code, retry_at=retry_at, recipe=None)
                return others
            finish(session, draft_id, status=DraftStatus.failed, error=code, recipe=None, ai_model=None, ai_local=None)
            return others
        images = draft.source_type == DraftSource.image
        ai_model = ai_model_used(repos, images=images) if used_ai else None
        readers = ai_providers_used(repos, images=images) if used_ai else []
        ai_local = await stays_home([reader.base_url for reader in readers])  # D107: did the text stay home?
        finish(
            session,
            draft_id,
            status=DraftStatus.ready,
            error=None,
            retry_at=None,
            recipe=recognized,
            source_url=draft.source_url,  # a post may have led to its recipe page
            source_url_normalized=normalize_url(draft.source_url) if draft.source_url else None,
            ai_model=ai_model,
            ai_local=ai_local,
            warnings=[warning.model_dump(mode="json", by_alias=True) for warning in warnings],
        )
        notify_draft_ready(draft.household_id, recipe.name or "")  # D75: the household's people who asked for it
        return others


async def recognize_all(
    draft_ids: list[UUID4], *, user: PrivateUser, household: HouseholdOut, translator: Translator
) -> None:
    """Recognizes the drafts of one file import one after the other (D62). Before each, the drafts still waiting get
    a fresh update time, so a long queue is not taken for interrupted recognitions by the stale check."""
    for n, draft_id in enumerate(draft_ids):
        with session_context() as session:
            session.execute(
                sa.update(KhDraft)
                .where(KhDraft.id.in_(draft_ids[n:]), KhDraft.status == DraftStatus.working)
                .values(update_at=get_utc_now())
            )
            session.commit()
        await recognize(draft_id, user=user, household=household, translator=translator)
