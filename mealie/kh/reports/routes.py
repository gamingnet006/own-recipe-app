"""KH: problem reports (D97): anyone signed in reports under /api/kh/reports; the admins read, tick off and delete
their group's reports under /api/kh/admin/reports."""

from typing import Annotated

from fastapi import File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import UUID4

from mealie.kh.features.settings import get_kh_settings
from mealie.kh.notifications.events import notify_report
from mealie.kh.reports.models import KhBugReport
from mealie.kh.reports.schemas import ReportCreated, ReportDone, ReportOut
from mealie.kh.reports.service import create_report, delete_report, group_report, group_reports, photo_path
from mealie.routes._base import BaseUserController, controller
from mealie.routes._base.routers import AdminAPIRouter, UserAPIRouter

router = UserAPIRouter(prefix="/reports")
admin_router = AdminAPIRouter(prefix="/admin/reports")


@controller(router)
class KhReportsController(BaseUserController):
    """Reporting a problem."""

    @router.post("", response_model=ReportCreated, status_code=status.HTTP_201_CREATED)
    async def report(
        self,
        request: Request,
        text: Annotated[str, Form()],
        kind: Annotated[str, Form()] = "bug",
        page: Annotated[str | None, Form()] = None,
        file: Annotated[UploadFile | None, File()] = None,
    ) -> ReportCreated:
        """Stores what went wrong (KIND "bug") or an idea ("idea"), tells the group's admins and returns the new
        report's id. 422 with code "kind", "text", "too_large" or "not_an_image" stores nothing."""
        limit = get_kh_settings().draft_max_image_mb * 1024 * 1024
        photo = await file.read(limit + 1) if file else None  # one byte more is enough to tell "too large"
        try:
            created = create_report(
                self.session, self.user, kind, text, page, request.headers.get("user-agent", ""), photo or None
            )
        except ValueError as error:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail={"code": str(error)}) from error
        notify_report(self.user.id, self.group_id, created.kind, created.reporter, created.text)  # D75
        return ReportCreated(id=created.id)


@controller(admin_router)
class KhReportsAdminController(BaseUserController):
    """The admins' list of their group's reports."""

    def _report(self, report_id: UUID4) -> KhBugReport:
        if (report := group_report(self.session, self.group_id, report_id)) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return report

    @admin_router.get("", response_model=list[ReportOut])
    def reports(self) -> list[ReportOut]:
        """The group's newest reports, newest first."""
        return [ReportOut.model_validate(report) for report in group_reports(self.session, self.group_id)]

    @admin_router.patch("/{report_id}", response_model=ReportOut)
    def mark(self, report_id: UUID4, data: ReportDone) -> ReportOut:
        """Ticks a report off as done, or opens it again."""
        report = self._report(report_id)
        report.done = data.done
        self.session.commit()
        return ReportOut.model_validate(report)

    @admin_router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete(self, report_id: UUID4) -> None:
        """Deletes a report with its photo."""
        delete_report(self.session, self._report(report_id))

    @admin_router.get("/{report_id}/photo")
    def photo(self, report_id: UUID4) -> FileResponse:
        """The report's photo; 404 without one."""
        path = photo_path(self._report(report_id).id)
        if not path.exists():
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return FileResponse(path, media_type="image/webp")
