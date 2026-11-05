from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dto.event import EventCreate, EventResponse
from app.core.database import get_session
from app.core.dependencies import get_current_user, require_roles
from app.core.security import require_api_key
from app.infrastructure.models.models import Event, User, UserRole

router = APIRouter(
    prefix="/events",
    tags=["events"],
    dependencies=[Depends(require_api_key)],
)


@router.get("", response_model=list[EventResponse])
async def list_events(
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[Event]:
    result = await session.execute(select(Event).order_by(Event.start_date))
    return list(result.scalars().all())


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(UserRole.admin))],
)
async def create_event(
    payload: EventCreate,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Event:
    event = Event(**payload.model_dump())
    session.add(event)
    await session.commit()
    await session.refresh(event)
    return event
