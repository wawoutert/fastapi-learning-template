from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models import Task
from app.schemas import TaskCreate, TaskUpdate


async def list_tasks(
    session: AsyncSession, owner_id: int, *, limit: int, offset: int, done: bool | None = None
) -> tuple[Sequence[Task], int]:
    query = select(Task).where(Task.owner_id == owner_id)
    if done is not None:
        query = query.where(Task.done == done)

    total = await session.scalar(select(func.count()).select_from(query.subquery()))
    rows = await session.scalars(query.order_by(Task.id.desc()).limit(limit).offset(offset))
    return rows.all(), total or 0


async def get_task(session: AsyncSession, owner_id: int, task_id: int) -> Task:
    # Filtering by owner here is the authorization check. Another user's task returns
    # 404 (not 403) so we don't even confirm that it exists.
    task = await session.scalar(select(Task).where(Task.id == task_id, Task.owner_id == owner_id))
    if task is None:
        raise NotFoundError(f"Task {task_id} not found")
    return task


async def create_task(session: AsyncSession, owner_id: int, data: TaskCreate) -> Task:
    task = Task(owner_id=owner_id, **data.model_dump())
    session.add(task)
    await session.commit()
    return task


async def update_task(session: AsyncSession, owner_id: int, task_id: int, data: TaskUpdate) -> Task:
    task = await get_task(session, owner_id, task_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    await session.commit()
    return task


async def delete_task(session: AsyncSession, owner_id: int, task_id: int) -> None:
    task = await get_task(session, owner_id, task_id)
    await session.delete(task)
    await session.commit()
