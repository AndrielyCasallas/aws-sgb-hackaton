from decimal import Decimal

from pydantic import BaseModel

from app.application.dto.project import ProjectResponse


class WinnerResponse(BaseModel):
    category: str
    description: str
    score: Decimal | None
    project: ProjectResponse | None
