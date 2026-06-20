"""
modules/core/application/service.py — фасад Core модуля.
Єдина точка входу для зовнішніх викликів через public_api.
Публікує інтеграційні події після операцій.
"""
from typing import List, Optional
from datetime import datetime

from modules.core.domain.errors import DomainError, NotFoundError, ValidationError, ConflictError
from modules.core.domain.factory import UserFactory, TaskFactory
from modules.core.domain.repositories import IUserRepository, ITaskRepository
from modules.core.infrastructure.sqlite_repositories import SqliteUserRepository, SqliteTaskRepository
from modules.core.infrastructure.auth import hash_password, verify_password, create_token
from modules.core.infrastructure.database import db
from modules.core.infrastructure.mapper import row_to_task

from modules.core.public_api import (
    TaskDTO, UserDTO, TokenDTO,
    CreateTaskRequest, UpdateTaskRequest,
    RegisterRequest, LoginRequest,
)
from shared.events import TaskCreatedEvent, TaskCompletedEvent, TaskDeletedEvent
from shared.event_bus import event_bus


def _task_to_dto(task) -> TaskDTO:
    return TaskDTO(
        id=task.id,
        user_id=task.user_id,
        title=task.title.value,
        status=task.status,
        created_at=task.created_at.isoformat() if task.created_at else "",
        updated_at=task.updated_at.isoformat() if task.updated_at else "",
    )


class CoreService:
    """
    Публічний фасад Core модуля.
    Інші модулі викликають тільки методи цього класу.
    """

    def __init__(self):
        self._user_repo = SqliteUserRepository()
        self._task_repo = SqliteTaskRepository()

    # ── Auth ──────────────────────────────────────────────────────────────────

    def register(self, req: RegisterRequest) -> UserDTO:
        if len(req.password) < 6:
            raise ValidationError("Пароль повинен бути не менше 6 символів")
        password_hash = hash_password(req.password)
        user = UserFactory.create(req.email, password_hash, self._user_repo)
        saved = self._user_repo.save(user)
        return UserDTO(id=saved.id, email=saved.email.value,
                       created_at=saved.created_at.isoformat() if saved.created_at else "")

    def login(self, req: LoginRequest) -> TokenDTO:
        user = self._user_repo.find_by_email(req.email.strip().lower())
        if not user or not verify_password(req.password, user.password_hash):
            raise ValidationError("Невірний email або пароль")
        return TokenDTO(access_token=create_token(user.id))

    # ── Tasks ─────────────────────────────────────────────────────────────────

    def create_task(self, req: CreateTaskRequest) -> TaskDTO:
        task = TaskFactory.create(req.user_id, req.title, req.description, req.deadline)
        saved = self._task_repo.save(task)
        dto = _task_to_dto(saved)

        # Публікуємо інтеграційну подію — аналітика підпишеться
        event_bus.publish(TaskCreatedEvent(
            task_id=saved.id,
            user_id=saved.user_id,
            title=saved.title.value,
        ))
        return dto

    def get_task(self, task_id: int, user_id: int) -> TaskDTO:
        task = self._task_repo.find_by_id(task_id, user_id)
        if not task:
            raise NotFoundError("Завдання не знайдено")
        return _task_to_dto(task)

    def list_tasks(self, user_id: int, status: Optional[str] = None) -> List[TaskDTO]:
        tasks = self._task_repo.find_all_by_user(user_id)
        if status:
            tasks = [t for t in tasks if t.status == status]
        return [_task_to_dto(t) for t in tasks]

    def update_task(self, req: UpdateTaskRequest) -> TaskDTO:
        task = self._task_repo.find_by_id(req.task_id, req.user_id)
        if not task:
            raise NotFoundError("Завдання не знайдено")
        TaskFactory.update(task, req.title, req.description, req.deadline)
        updated = self._task_repo.update(task)
        return _task_to_dto(updated)

    def delete_task(self, task_id: int, user_id: int) -> None:
        task = self._task_repo.find_by_id(task_id, user_id)
        if not task:
            raise NotFoundError("Завдання не знайдено")
        self._task_repo.delete(task_id, user_id)
        event_bus.publish(TaskDeletedEvent(task_id=task_id, user_id=user_id))

    def complete_task(self, task_id: int, user_id: int) -> TaskDTO:
        task = self._task_repo.find_by_id(task_id, user_id)
        if not task:
            raise NotFoundError("Завдання не знайдено")
        task.complete()
        updated = self._task_repo.update(task)
        event_bus.publish(TaskCompletedEvent(
            task_id=task_id,
            user_id=user_id,
            title=task.title.value,
        ))
        return _task_to_dto(updated)
