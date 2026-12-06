from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import CurrentUser, SessionDep, SettingsDep
from app.core.security import create_access_token
from app.schemas import Token, UserCreate, UserRead
from app.services import users as user_service

router = APIRouter(tags=["auth"])


@router.post("/auth/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(data: UserCreate, session: SessionDep):
    return await user_service.create_user(session, data)


@router.post("/auth/token", response_model=Token)
async def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: SessionDep,
    settings: SettingsDep,
):
    """OAuth2 password flow (the "Authorize" button in /docs uses this). `username` = email."""
    user = await user_service.authenticate(session, form.username, form.password)
    return Token(access_token=create_access_token(str(user.id), settings))


@router.get("/users/me", response_model=UserRead)
async def read_me(user: CurrentUser):
    return user
