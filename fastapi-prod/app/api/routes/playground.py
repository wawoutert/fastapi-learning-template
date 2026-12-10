from fastapi import APIRouter

router = APIRouter(prefix="/playground", tags=["playground"])


@router.get("/ping")
async def ping() -> dict[str, str]:
    return {"message": "pong"}

@router.get("/square/{number}")
async def square(number: int) -> dict[str, int]:
    return {"number": number, "square": number**2}
