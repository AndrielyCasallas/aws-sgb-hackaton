from fastapi import HTTPException, status

from app.core.security import create_access_token, hash_password, verify_password
from app.infrastructure.models.models import User, UserRole
from app.infrastructure.repositories.user_repository import UserRepository


class AuthService:
    def __init__(self, users: UserRepository) -> None:
        self.users = users

    async def authenticate(self, email: str, password: str) -> str:
        user = await self.users.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return create_access_token(user.id, user.role)

    async def register(self, name: str, email: str, phone: str | None, password: str) -> User:
        if await self.users.get_by_email(email):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
        user = User(
            name=name,
            email=email,
            phone=phone,
            password_hash=hash_password(password),
            role=UserRole.participant,
        )
        return await self.users.add(user)
