"""KH: what the problem report routes take and return (D97)."""

from datetime import datetime

from pydantic import UUID4, ConfigDict

from mealie.schema._mealie import MealieModel


class ReportOut(MealieModel):
    """One report as the admins' list shows it."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID4
    kind: str
    reporter: str
    text: str
    page: str | None = None
    version: str
    device: str
    has_photo: bool
    done: bool
    created_at: datetime


class ReportCreated(MealieModel):
    """The new report's id."""

    id: UUID4


class ReportDone(MealieModel):
    """Marks a report as done or open again."""

    done: bool
