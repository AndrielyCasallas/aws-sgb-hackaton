import secrets
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.application.dto.event import (
    AssignmentResponse,
    EventAdminResponse,
    EventCreate,
    EventResponse,
    EventUpdate,
    JoinEventRequest,
    JoinEventResponse,
    TopicCreate,
    TopicResponse,
)
from app.core.database import get_session
from app.core.dependencies import get_current_user, require_roles
from app.core.security import require_api_key
from app.infrastructure.models.models import (
    Event,
    EventTopic,
    ParticipantTopicAssignment,
    User,
    UserRole,
    event_participants,
)

router = APIRouter(
    prefix="/events",
    tags=["events"],
    dependencies=[Depends(require_api_key)],
)


@router.get("", response_model=list[EventResponse])
async def list_events(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[Event]:
    query = select(Event).order_by(Event.start_date)
    if current_user.role == UserRole.participant:
        query = query.join(
            event_participants,
            event_participants.c.event_id == Event.id,
        ).where(event_participants.c.user_id == current_user.id)
    result = await session.execute(query)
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
    event = Event(**payload.model_dump(), access_code=secrets.token_urlsafe(6).upper())
    session.add(event)
    await session.commit()
    await session.refresh(event)
    return event


@router.get(
    "/admin/list",
    response_model=list[EventAdminResponse],
    dependencies=[Depends(require_roles(UserRole.admin))],
)
async def list_admin_events(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[Event]:
    result = await session.execute(select(Event).order_by(Event.start_date))
    return list(result.scalars().all())


@router.post("/join", response_model=JoinEventResponse)
async def join_event(
    payload: JoinEventRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> JoinEventResponse:
    if current_user.role != UserRole.participant:
        raise HTTPException(status_code=403, detail="Only participants can join events")
    event = await session.scalar(
        select(Event).where(Event.access_code == payload.access_code.upper(), Event.is_active)
    )
    if event is None:
        raise HTTPException(status_code=404, detail="Invalid or inactive event code")

    assignment = await session.scalar(
        select(ParticipantTopicAssignment)
        .options(selectinload(ParticipantTopicAssignment.topic))
        .where(
            ParticipantTopicAssignment.event_id == event.id,
            ParticipantTopicAssignment.participant_id == current_user.id,
        )
    )
    if assignment is not None:
        return JoinEventResponse(event=event, assignment=assignment)

    joined_event = await session.scalar(
        select(Event)
        .join(event_participants, event_participants.c.event_id == Event.id)
        .where(
            event_participants.c.user_id == current_user.id,
            Event.id != event.id,
            Event.is_active,
            Event.end_date > datetime.now(),
        )
    )
    if joined_event is not None:
        raise HTTPException(
            status_code=409,
            detail=f"You are already participating in '{joined_event.name}' until it ends",
        )
    topics = list(
        (
            await session.execute(
                select(EventTopic).where(EventTopic.event_id == event.id, EventTopic.is_active)
            )
        ).scalars()
    )
    used_topic_ids = set(
        (
            await session.execute(
                select(ParticipantTopicAssignment.topic_id).where(
                    ParticipantTopicAssignment.event_id == event.id
                )
            )
        ).scalars()
    )
    available_topics = [topic for topic in topics if topic.id not in used_topic_ids]
    if not available_topics:
        raise HTTPException(status_code=409, detail="No unique topics are available for this event")
    assignment = ParticipantTopicAssignment(
        event_id=event.id,
        participant_id=current_user.id,
        topic_id=secrets.choice(available_topics).id,
    )
    session.add(assignment)
    await session.execute(
        event_participants.insert().values(event_id=event.id, user_id=current_user.id)
    )
    await session.flush()
    await session.refresh(assignment)
    await session.refresh(assignment, attribute_names=["topic"])
    await session.commit()

    return JoinEventResponse(event=event, assignment=assignment)


@router.put(
    "/{event_id}",
    response_model=EventResponse,
    dependencies=[Depends(require_roles(UserRole.admin))],
)
async def update_event(
    event_id: str,
    payload: EventUpdate,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Event:
    event = await session.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    duplicate = await session.scalar(
        select(Event).where(Event.slug == payload.slug, Event.id != event_id)
    )
    if duplicate:
        raise HTTPException(status_code=409, detail="Event slug already exists")
    for field, value in payload.model_dump().items():
        setattr(event, field, value)
    await session.commit()
    await session.refresh(event)
    return event


@router.patch(
    "/{event_id}/status",
    response_model=EventResponse,
    dependencies=[Depends(require_roles(UserRole.admin))],
)
async def set_event_status(
    event_id: str,
    is_active: bool,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Event:
    event = await session.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    event.is_active = is_active
    await session.commit()
    await session.refresh(event)
    return event


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_roles(UserRole.admin))],
)
async def delete_event(
    event_id: str,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    event = await session.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    await session.delete(event)
    await session.commit()


@router.post(
    "/{event_id}/topics",
    response_model=list[TopicResponse],
    dependencies=[Depends(require_roles(UserRole.admin))],
)
async def create_topics(
    event_id: str,
    payload: list[TopicCreate],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[EventTopic]:
    if await session.get(Event, event_id) is None:
        raise HTTPException(status_code=404, detail="Event not found")
    slugs = [topic.slug for topic in payload]
    if len(slugs) != len(set(slugs)):
        raise HTTPException(status_code=422, detail="Topic slugs must be unique")
    existing_slugs = set(
        (
            await session.execute(
                select(EventTopic.slug).where(
                    EventTopic.event_id == event_id,
                    EventTopic.slug.in_(slugs),
                )
            )
        ).scalars()
    )
    if existing_slugs:
        raise HTTPException(
            status_code=409,
            detail=f"Topics already exist for this event: {', '.join(sorted(existing_slugs))}",
        )
    topics = [EventTopic(event_id=event_id, **topic.model_dump()) for topic in payload]
    session.add_all(topics)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Could not save topics for this event") from exc
    return topics


@router.get("/{event_id}/topics", response_model=list[TopicResponse])
async def list_topics(
    event_id: str,
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[EventTopic]:
    result = await session.execute(
        select(EventTopic).where(EventTopic.event_id == event_id, EventTopic.is_active)
    )
    return list(result.scalars().all())


@router.get("/{event_id}/assignments/me", response_model=AssignmentResponse | None)
async def my_assignments(
    event_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ParticipantTopicAssignment | None:
    result = await session.execute(
        select(ParticipantTopicAssignment)
        .options(selectinload(ParticipantTopicAssignment.topic))
        .where(
            ParticipantTopicAssignment.event_id == event_id,
            ParticipantTopicAssignment.participant_id == current_user.id,
        )
    )
    return result.scalar_one_or_none()
