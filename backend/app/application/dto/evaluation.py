from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class EvaluationCreate(BaseModel):
    criterion_one_score: Decimal = Field(ge=1, le=10, decimal_places=1)
    criterion_two_score: Decimal = Field(ge=1, le=10, decimal_places=1)
    criterion_three_score: Decimal = Field(ge=1, le=10, decimal_places=1)
    criterion_four_score: Decimal = Field(ge=1, le=10, decimal_places=1)


class EvaluationResponse(BaseModel):
    id: str
    project_id: str
    jury_id: str
    criterion_one_score: Decimal
    criterion_two_score: Decimal
    criterion_three_score: Decimal
    criterion_four_score: Decimal
    total_score: Decimal
    updated_at: datetime

    model_config = {"from_attributes": True}
