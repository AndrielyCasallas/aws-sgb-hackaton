from datetime import datetime

from pydantic import BaseModel, Field


class EventCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    slug: str = Field(min_length=1, max_length=150)
    description: str | None = None
    start_date: datetime
    end_date: datetime
    is_active: bool = True


class EventResponse(BaseModel):
    id: str
    name: str
    slug: str
    description: str | None
    start_date: datetime
    end_date: datetime
    is_active: bool

    model_config = {"from_attributes": True}
