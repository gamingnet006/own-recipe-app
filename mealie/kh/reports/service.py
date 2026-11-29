"""KH: stores problem reports (D97) with an optional photo in Mealie's data folder, so every backup carries them, and
writes the bell entry for the group's admins."""

from pathlib import Path

import sqlalchemy as sa
from pydantic import UUID4
from sqlalchemy.orm import Session

from mealie.core.config import get_app_dirs
from mealie.kh.drafts.files import WEBP_QUALITY, prepare_original
from mealie.kh.features.settings import get_kh_settings
from mealie.kh.notices.service import NoticeKind, notify
from mealie.kh.reports.models import KhBugReport
from mealie.kh.system.checks import kh_version
from mealie.schema.user.user import PrivateUser

MAX_TEXT = 2000
MAX_PAGE = 300  # longer addresses and device names are cut, not refused: they are only hints
MAX_DEVICE = 300
MAX_LISTED = 200
KINDS: dict[str, NoticeKind] = {"bug": "bug_report", "idea": "idea_report"}  # a report's kind and its bell entry


def photo_path(report_id: UUID4 | str) -> Path:
    """Where a report's photo lies."""
    return get_app_dirs().DATA_DIR / "kh" / "reports" / f"{report_id}.webp"


def create_report(
    session: Session, user: PrivateUser, kind: str, text: str, page: str | None, device: str, photo: bytes | None
) -> KhBugReport:
    """Stores the report (KIND "bug" or "idea") and its photo and writes the bell entry. Raises ValueError("kind"),
    ValueError("text") for an empty or too long text and ValueError("too_large"/"not_an_image") for the photo, before
    anything is stored."""
    if kind not in KINDS:
        raise ValueError("kind")
    text = text.strip()
    if not text or len(text) > MAX_TEXT:
        raise ValueError("text")
    image = prepare_original(photo, get_kh_settings().draft_max_image_mb) if photo else None
    reporter = user.full_name or user.username
    report = KhBugReport(
        session=session,
        group_id=user.group_id,
        user_id=user.id,
        kind=kind,
        reporter=reporter,
        text=text,
        page=(page or "").strip()[:MAX_PAGE] or None,
        version=kh_version(get_kh_settings().image),
        device=device[:MAX_DEVICE],
        has_photo=image is not None,
    )
    session.add(report)
    session.flush()
    if image is not None:
        path = photo_path(report.id)
        path.parent.mkdir(parents=True, exist_ok=True)
        image.save(path, format="WEBP", quality=WEBP_QUALITY)
    notify(session, user.group_id, KINDS[kind], provider=reporter)  # commits the report too
    return report


def group_reports(session: Session, group_id: UUID4) -> list[KhBugReport]:
    """The group's newest reports, newest first."""
    query = (
        sa.select(KhBugReport)
        .where(KhBugReport.group_id == group_id)
        .order_by(KhBugReport.created_at.desc())
        .limit(MAX_LISTED)
    )
    return list(session.execute(query).scalars())


def group_report(session: Session, group_id: UUID4, report_id: UUID4) -> KhBugReport | None:
    """One report of the group, or None for a report of another group."""
    report = session.get(KhBugReport, report_id)
    return report if report is not None and report.group_id == group_id else None


def delete_report(session: Session, report: KhBugReport) -> None:
    """Deletes the report and its photo."""
    photo_path(report.id).unlink(missing_ok=True)
    session.delete(report)
    session.commit()
