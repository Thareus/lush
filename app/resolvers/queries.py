import strawberry
from typing import List, Optional
from sqlalchemy import or_
from strawberry.types import Info
from app.models.task import TaskModel
from app.types.task import Task

@strawberry.type
class TaskQueries:
    @strawberry.field
    def task(self, info: Info, id: int) -> Optional[Task]:
        db = info.context.db
        task_model = db.query(TaskModel).filter(TaskModel.id == id).first()
        if not task_model:
            return None
        return Task.from_db(task_model)

    @strawberry.field
    def tasks(self, info: Info, search: Optional[str] = None) -> List[Task]:
        db = info.context.db
        query = db.query(TaskModel)

        if search:
            query = query.filter(
                or_(
                    TaskModel.title.ilike(f"{search}%")
                )
            )

        tasks = query.order_by(TaskModel.created_at.desc()).all()
        return [Task.from_db(task) for task in tasks]