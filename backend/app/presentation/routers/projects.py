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
from app.infrastructure.models.models import Evaluation, Project, User, UserRole

router = APIRouter(
    prefix="/projects",
    tags=["projects"],
    dependencies=[Depends(require_api_key)],
)

WINNER_CATEGORIES = (
    (
        "🏆",
        "Mejor videojuego",
        "Premio principal: mejor resultado integral.",
        Evaluation.total_score,
    ),
    (
        "✨",
        "Juego más creativo",
        "La idea y las mecánicas más originales.",
        Evaluation.criterion_two_score,
    ),
    (
        "🎮",
        "Mejor experiencia de juego",
        "La propuesta más entretenida y disfrutable.",
        Evaluation.criterion_one_score,
    ),
    (
        "🎨",
        "Mejor diseño",
        "La propuesta visual más coherente y atractiva.",
        Evaluation.criterion_three_score,
    ),
    (
        "⚙️",
        "Mejor ejecución técnica y web",
        "El juego que mejor funciona en el navegador.",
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
        query = (
            select(Project, func.avg(score_field).label("score"))
            .join(Evaluation, Evaluation.project_id == Project.id)
            .group_by(Project.id)
            .order_by(func.avg(score_field).desc(), Project.created_at.asc(), Project.id.asc())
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
    scores["total_score"] = sum(scores.values(), Decimal("0.00"))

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
    project = Project(
        event_id=payload.event_id,
        user_id=current_user.id,
        title=payload.title,
        description=payload.description,
        repository_url=str(payload.repository_url),
        demo_url=str(payload.demo_url),
    )
    session.add(project)
    await session.commit()
    await session.refresh(project)
    return project
