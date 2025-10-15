import strawberry
from typing import Optional
from strawberry.types import Info
from app.models.task import TaskModel
from app.types.task import Task

@strawberry.type
class TaskMutations:
    @strawberry.mutation
    def add_task(self, info: Info, title: str) -> Task:
        db = info.context.db
        task = TaskModel(title=title)
        db.add(task)
        db.commit()
        db.refresh(task)
        return Task.from_db(task)

    @strawberry.mutation
    def toggle_task(self, info: Info, id: int) -> Optional[Task]:
        db = info.context.db
        task = db.query(TaskModel).filter(TaskModel.id == id).first()
        if not task:
            return None

        task.completed = not task.completed
        db.commit()
        db.refresh(task)
        return Task.from_db(task)

    @strawberry.mutation
    def delete_task(self, info: Info, id: int) -> Optional[Task]:
        db = info.context.db
        task = db.query(TaskModel).filter(TaskModel.id == id).first()
        if not task:
            return None

        task_data = Task.from_db(task)
        db.delete(task)
        db.commit()
        return task_data