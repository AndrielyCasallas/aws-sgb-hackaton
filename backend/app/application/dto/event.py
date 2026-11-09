from datetime import datetime

from pydantic import BaseModel, Field, model_validator


class EventCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    slug: str = Field(min_length=1, max_length=150)
    description: str | None = None
    start_date: datetime
    end_date: datetime
    is_active: bool = True

    @model_validator(mode="after")
    def validate_dates(self) -> "EventCreate":
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class EventUpdate(EventCreate):
    pass


class EventResponse(BaseModel):
    id: str
    name: str
    slug: str
    description: str | None
    start_date: datetime
    end_date: datetime
    is_active: bool

    model_config = {"from_attributes": True}


class EventAdminResponse(EventResponse):
    access_code: str


class TopicCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    slug: str = Field(min_length=1, max_length=150)
    description: str | None = None


class TopicResponse(TopicCreate):
    id: str
    event_id: str
    is_active: bool

    model_config = {"from_attributes": True}


class AssignmentResponse(BaseModel):
    id: str
    event_id: str
    participant_id: str
    topic: TopicResponse

    model_config = {"from_attributes": True}


class JoinEventRequest(BaseModel):
    access_code: str = Field(min_length=4, max_length=20)


class JoinEventResponse(BaseModel):
    event: EventResponse
    assignment: AssignmentResponse
