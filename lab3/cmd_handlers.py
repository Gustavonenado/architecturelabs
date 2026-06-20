"""
application/commands/handlers.py — обробники команд.
Кожен handler: одна команда, одна відповідальність.
Команди не повертають даних (окрім ID при створенні).
"""
from factory import UserFactory, TaskFactory
from repositories import IUserRepository, ITaskRepository
from errors import ValidationError, NotFoundError

from cmd_commands import (
    RegisterUserCommand, LoginUserCommand,
    CreateTaskCommand, UpdateTaskCommand,
    DeleteTaskCommand, CompleteTaskCommand,
)


class RegisterUserHandler:
    def __init__(self, user_repo: IUserRepository, hash_password_fn):
        self._user_repo = user_repo
        self._hash_fn = hash_password_fn

    def handle(self, cmd: RegisterUserCommand) -> int:
        """Повертає ID створеного користувача."""
        if len(cmd.password) < 6:
            raise ValidationError("Пароль повинен бути не менше 6 символів")
        password_hash = self._hash_fn(cmd.password)
        user = UserFactory.create(cmd.email, password_hash, self._user_repo)
        saved = self._user_repo.save(user)
        return saved.id


class LoginUserHandler:
    def __init__(self, user_repo: IUserRepository,
                 verify_password_fn, create_token_fn):
        self._user_repo = user_repo
        self._verify = verify_password_fn
        self._token = create_token_fn

    def handle(self, cmd: LoginUserCommand) -> str:
        """Повертає JWT-токен."""
        user = self._user_repo.find_by_email(cmd.email.strip().lower())
        if not user or not self._verify(cmd.password, user.password_hash):
            raise ValidationError("Невірний email або пароль")
        return self._token(user.id)


class CreateTaskHandler:
    def __init__(self, task_repo: ITaskRepository):
        self._task_repo = task_repo

    def handle(self, cmd: CreateTaskCommand) -> int:
        """Повертає ID створеного завдання."""
        task = TaskFactory.create(
            user_id=cmd.user_id,
            title=cmd.title,
            description=cmd.description,
            deadline=cmd.deadline,
        )
        saved = self._task_repo.save(task)
        return saved.id


class UpdateTaskHandler:
    def __init__(self, task_repo: ITaskRepository):
        self._task_repo = task_repo

    def handle(self, cmd: UpdateTaskCommand) -> None:
        task = self._task_repo.find_by_id(cmd.task_id, cmd.user_id)
        if not task:
            raise NotFoundError("Завдання не знайдено")
        TaskFactory.update(task, cmd.title, cmd.description, cmd.deadline)
        self._task_repo.update(task)


class DeleteTaskHandler:
    def __init__(self, task_repo: ITaskRepository):
        self._task_repo = task_repo

    def handle(self, cmd: DeleteTaskCommand) -> None:
        task = self._task_repo.find_by_id(cmd.task_id, cmd.user_id)
        if not task:
            raise NotFoundError("Завдання не знайдено")
        self._task_repo.delete(cmd.task_id, cmd.user_id)


class CompleteTaskHandler:
    def __init__(self, task_repo: ITaskRepository):
        self._task_repo = task_repo

    def handle(self, cmd: CompleteTaskCommand) -> None:
        task = self._task_repo.find_by_id(cmd.task_id, cmd.user_id)
        if not task:
            raise NotFoundError("Завдання не знайдено")
        task.complete()  # бізнес-логіка в entity
        self._task_repo.update(task)
