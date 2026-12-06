"""User business logic. No FastAPI imports here: services are plain, testable Python."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import DUMMY_HASH, hash_password, verify_password
from app.models import User
from app.schemas import UserCreate


async def create_user(session: AsyncSession, data: UserCreate) -> User:
    # Argon2 is deliberately slow CPU work; run it in a thread so the event loop
    # keeps serving other requests meanwhile.
    hashed = await run_in_threadpool(hash_password, data.password)
    user = User(email=data.email.lower(), hashed_password=hashed)
    session.add(user)
    try:
        await session.commit()
    except IntegrityError as exc:
        # Rely on the UNIQUE constraint, not a "check then insert" (which races).
        await session.rollback()
        raise ConflictError("Email is already registered") from exc
    return user


async def authenticate(session: AsyncSession, email: str, password: str) -> User:
    user = await session.scalar(select(User).where(User.email == email.lower()))
    hashed = user.hashed_password if user else DUMMY_HASH
    valid = await run_in_threadpool(verify_password, password, hashed)
    if user is None or not valid or not user.is_active:
        # Same message for every failure: don't reveal which part was wrong.
        raise AuthenticationError("Incorrect email or password")
    return user
