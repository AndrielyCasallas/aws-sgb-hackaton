from pydantic import AnyHttpUrl, BaseModel, Field


class ProjectCreate(BaseModel):
    event_id: str = Field(min_length=36, max_length=36)
    title: str = Field(min_length=1, max_length=150)
    description: str = Field(min_length=1)
    repository_url: AnyHttpUrl | None = None
    demo_url: AnyHttpUrl
    technology_ids: list[str] = Field(default_factory=list)


class ProjectResponse(BaseModel):
    id: str
    event_id: str
    user_id: str
    title: str
    description: str
    repository_url: str | None
    demo_url: str | None

    model_config = {"from_attributes": True}
