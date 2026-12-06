# Import every model here so Base.metadata knows about all tables (Alembic relies on this).
from app.models.task import Task
from app.models.user import User

__all__ = ["Task", "User"]
