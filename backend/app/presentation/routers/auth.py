from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dto.auth import RegisterRequest, TokenResponse, UserResponse
from app.application.services.auth_service import AuthService
from app.core.database import get_session
from app.core.security import require_api_key
from app.infrastructure.repositories.user_repository import UserRepository

router = APIRouter(
    prefix="/auth",
    tags=["auth"],
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_api_key)],
)
async def register(
    payload: RegisterRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserResponse:
    user = await AuthService(UserRepository(session)).register(
        payload.name, str(payload.email), payload.phone, payload.password
    )
    await session.commit()
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenResponse)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TokenResponse:
    try:
        email = TypeAdapter(EmailStr).validate_python(form_data.username)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The username field must contain a valid email address",
        ) from exc

    token = await AuthService(UserRepository(session)).authenticate(str(email), form_data.password)
    return TokenResponse(access_token=token)
