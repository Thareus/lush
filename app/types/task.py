from datetime import datetime
from typing import Optional
import strawberry
from app.models.task import TaskModel

# Strawberry GraphQL Type
@strawberry.type
class Task:
    id: int
    title: str
    completed: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    @classmethod
    def from_db(cls, model: TaskModel) -> "Task":
        return cls(
            id=model.id,
            title=model.title,
            completed=model.completed,
            created_at=model.created_at,
            updated_at=model.updated_at
        )