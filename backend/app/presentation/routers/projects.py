from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dto.evaluation import EvaluationCreate, EvaluationResponse
from app.application.dto.project import ProjectCreate, ProjectResponse
from app.application.dto.winner import WinnerResponse
from app.core.database import get_session
from app.core.dependencies import get_current_user, require_roles
from app.core.security import require_api_key
from app.infrastructure.models.models import (
    Evaluation,
    Event,
    ParticipantTopicAssignment,
    Project,
    User,
    UserRole,
)

router = APIRouter(
    prefix="/projects",
    tags=["projects"],
    dependencies=[Depends(require_api_key)],
)

WINNER_CATEGORIES = (
    (
        "🏆",
        "Mejor Videojuego",
        "Mayor promedio en el puntaje total acumulado de todas las categorías.",
        Evaluation.total_score,
    ),
    (
        "✨",
        "Juego Más Creativo",
        "Mayor promedio en creatividad, innovación y traducción mecánica del problema técnico asignado.",
        Evaluation.criterion_two_score,
    ),
    (
        "🎮",
        "Mejor Experiencia de Juego",
        "Mayor promedio en jugabilidad, diversión e interactividad.",
        Evaluation.criterion_three_score,
    ),
    (
        "🎨",
        "Mejor Diseño",
        "Mayor promedio en diseño, estética y coherencia visual del entorno web.",
        Evaluation.criterion_three_score,
    ),
    (
        "⚙️",
        "Mejor Ejecución Técnica y Web",
        "Mayor promedio en ejecución técnica y estabilidad web, incluyendo despliegue en Itch.io.",
        Evaluation.criterion_four_score,
    ),
)


@router.get(
    "",
    response_model=list[ProjectResponse],
    dependencies=[Depends(require_roles(UserRole.jury, UserRole.admin))],
)
async def list_projects(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[Project]:
    result = await session.execute(select(Project).order_by(Project.created_at.desc()))
    return list(result.scalars().all())


@router.get(
    "/winners",
    response_model=list[WinnerResponse],
    dependencies=[Depends(require_roles(UserRole.admin))],
)
async def list_winners(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[WinnerResponse]:
    winners: list[WinnerResponse] = []
    awarded_project_ids: set[str] = set()
    for emoji, category, description, score_field in WINNER_CATEGORIES:
        average_score = func.round(func.avg(score_field), 2)
        query = (
            select(Project, average_score.label("score"))
            .join(Evaluation, Evaluation.project_id == Project.id)
            .group_by(Project.id)
            .order_by(average_score.desc(), Project.created_at.asc(), Project.id.asc())
            .limit(1)
        )
        if awarded_project_ids:
            query = query.where(Project.id.not_in(awarded_project_ids))
        result = await session.execute(query)
        winner = result.first()
        if winner:
            awarded_project_ids.add(winner.Project.id)
        winners.append(
            WinnerResponse(
                category=category,
                emoji=emoji,
                description=description,
                score=winner.score if winner else None,
                project=winner.Project if winner else None,
            )
        )
    return winners


@router.get("/mine", response_model=list[ProjectResponse])
async def list_my_projects(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[Project]:
    result = await session.execute(
        select(Project)
        .where(Project.user_id == current_user.id)
        .order_by(Project.created_at.desc())
    )
    return list(result.scalars().all())


@router.get("/{project_id}/evaluations", response_model=list[EvaluationResponse])
async def list_project_evaluations(
    project_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[Evaluation]:
    project = await session.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    if current_user.role == UserRole.participant and project.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    result = await session.execute(
        select(Evaluation)
        .where(Evaluation.project_id == project_id)
        .order_by(Evaluation.updated_at.desc())
    )
    return list(result.scalars().all())


@router.post(
    "/{project_id}/evaluations",
    response_model=EvaluationResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(UserRole.jury, UserRole.admin))],
)
async def evaluate_project(
    project_id: str,
    payload: EvaluationCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Evaluation:
    project = await session.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    result = await session.execute(
        select(Evaluation).where(
            Evaluation.project_id == project_id,
            Evaluation.jury_id == current_user.id,
        )
    )
    evaluation = result.scalar_one_or_none()
    scores = payload.model_dump()
    scores["total_score"] = (
        scores["criterion_one_score"] * Decimal("0.30")
        + scores["criterion_two_score"] * Decimal("0.30")
        + scores["criterion_three_score"] * Decimal("0.25")
        + scores["criterion_four_score"] * Decimal("0.15")
    ).quantize(Decimal("0.01"))

    if evaluation is None:
        evaluation = Evaluation(
            project_id=project_id,
            jury_id=current_user.id,
            **scores,
        )
        session.add(evaluation)
    else:
        for field, value in scores.items():
            setattr(evaluation, field, value)

    await session.commit()
    await session.refresh(evaluation)
    return evaluation


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(UserRole.participant, UserRole.admin))],
)
async def create_project(
    payload: ProjectCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Project:
    event = await session.get(Event, payload.event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if current_user.role == UserRole.participant:
        existing_project = await session.scalar(
            select(Project).where(Project.user_id == current_user.id).limit(1)
        )
    else:
        existing_project = await session.scalar(
            select(Project).where(
                Project.event_id == payload.event_id,
                Project.user_id == current_user.id,
            )
        )
    if existing_project:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "You can only submit one project for one event"
                if current_user.role == UserRole.participant
                else "You can only submit one project for this event"
            ),
        )
    if current_user.role == UserRole.participant and await session.scalar(
        select(ParticipantTopicAssignment).where(
            ParticipantTopicAssignment.event_id == payload.event_id,
            ParticipantTopicAssignment.participant_id == current_user.id,
        )
    ) is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No topic assigned yet")
    project = Project(
        event_id=payload.event_id,
        user_id=current_user.id,
        title=payload.title,
        description=payload.description,
        repository_url=str(payload.repository_url) if payload.repository_url else None,
        demo_url=str(payload.demo_url),
    )
    session.add(project)
    await session.commit()
    await session.refresh(project)
    return project
