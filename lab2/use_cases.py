"""
application/use_cases.py — Use Cases (оркестрація).
Знає про домен і репозиторії, не знає про HTTP і БД.
"""
from datetime import datetime
from typing import List

from entities import Task, User
from factory import UserFactory, TaskFactory
from repositories import IUserRepository, ITaskRepository
from errors import NotFoundError, ValidationError, ConflictError

from dto import (
    RegisterDTO, LoginDTO, CreateTaskDTO, UpdateTaskDTO,
    TaskResponseDTO, UserResponseDTO, TokenDTO
)


def _task_to_dto(task: Task) -> TaskResponseDTO:
    return TaskResponseDTO(
        id=task.id,
        user_id=task.user_id,
        title=task.title.value,
        description=task.description,
        status=task.status,
        deadline=task.deadline.value.isoformat() if task.deadline else None,
        created_at=task.created_at.isoformat() if task.created_at else "",
        updated_at=task.updated_at.isoformat() if task.updated_at else "",
    )


class RegisterUseCase:
    def __init__(self, user_repo: IUserRepository, hash_password_fn):
        self._user_repo = user_repo
        self._hash_password = hash_password_fn

    def execute(self, dto: RegisterDTO) -> UserResponseDTO:
        if len(dto.password) < 6:
            raise ValidationError("Пароль повинен бути не менше 6 символів")

        password_hash = self._hash_password(dto.password)
        user = UserFactory.create(dto.email, password_hash, self._user_repo)
        saved = self._user_repo.save(user)

        return UserResponseDTO(
            id=saved.id,
            email=saved.email.value,
            created_at=saved.created_at.isoformat() if saved.created_at else "",
        )


class LoginUseCase:
    def __init__(self, user_repo: IUserRepository,
                 verify_password_fn, create_token_fn):
        self._user_repo = user_repo
        self._verify_password = verify_password_fn
        self._create_token = create_token_fn

    def execute(self, dto: LoginDTO) -> TokenDTO:
        user = self._user_repo.find_by_email(dto.email.strip().lower())
        if not user or not self._verify_password(dto.password, user.password_hash):
            raise ValidationError("Невірний email або пароль")

        token = self._create_token(user.id)
        return TokenDTO(access_token=token)


class ListTasksUseCase:
    def __init__(self, task_repo: ITaskRepository):
        self._task_repo = task_repo

    def execute(self, user_id: int) -> List[TaskResponseDTO]:
        tasks = self._task_repo.find_all_by_user(user_id)
        return [_task_to_dto(t) for t in tasks]


class GetTaskUseCase:
    def __init__(self, task_repo: ITaskRepository):
        self._task_repo = task_repo

    def execute(self, task_id: int, user_id: int) -> TaskResponseDTO:
        task = self._task_repo.find_by_id(task_id, user_id)
        if not task:
            raise NotFoundError("Завдання не знайдено")
        return _task_to_dto(task)


class CreateTaskUseCase:
    def __init__(self, task_repo: ITaskRepository):
        self._task_repo = task_repo

    def execute(self, dto: CreateTaskDTO) -> TaskResponseDTO:
        task = TaskFactory.create(
            user_id=dto.user_id,
            title=dto.title,
            description=dto.description,
            deadline=dto.deadline,
        )
        saved = self._task_repo.save(task)
        return _task_to_dto(saved)


class UpdateTaskUseCase:
    def __init__(self, task_repo: ITaskRepository):
        self._task_repo = task_repo

    def execute(self, dto: UpdateTaskDTO) -> TaskResponseDTO:
        task = self._task_repo.find_by_id(dto.task_id, dto.user_id)
        if not task:
            raise NotFoundError("Завдання не знайдено")

        TaskFactory.update(task, dto.title, dto.description, dto.deadline)
        updated = self._task_repo.update(task)
        return _task_to_dto(updated)


class DeleteTaskUseCase:
    def __init__(self, task_repo: ITaskRepository):
        self._task_repo = task_repo

    def execute(self, task_id: int, user_id: int) -> None:
        task = self._task_repo.find_by_id(task_id, user_id)
        if not task:
            raise NotFoundError("Завдання не знайдено")
        self._task_repo.delete(task_id, user_id)


class CompleteTaskUseCase:
    def __init__(self, task_repo: ITaskRepository):
        self._task_repo = task_repo

    def execute(self, task_id: int, user_id: int) -> TaskResponseDTO:
        task = self._task_repo.find_by_id(task_id, user_id)
        if not task:
            raise NotFoundError("Завдання не знайдено")

        task.complete()  # бізнес-логіка в entity
        updated = self._task_repo.update(task)
        return _task_to_dto(updated)
