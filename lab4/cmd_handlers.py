"""
application/commands/handlers.py — обробники команд.

Два варіанти комунікації з аудит-компонентом:
1. СИНХРОННИЙ: handler напряму викликає IAuditLog після операції.
   Якщо аудит падає — помилка ігнорується (основна операція вже виконана).
2. АСИНХРОННИЙ: handler публікує подію в EventBus.
   Підписник (AuditEventSubscriber) обробляє подію в окремому потоці.
   Основна операція не чекає на аудит.
"""
from factory import UserFactory, TaskFactory
from repositories import IUserRepository, ITaskRepository
from errors import ValidationError, NotFoundError

from cmd_commands import (
    RegisterUserCommand, LoginUserCommand,
    CreateTaskCommand, UpdateTaskCommand,
    DeleteTaskCommand, CompleteTaskCommand,
)
from audit_log import IAuditLog, AuditEntry
from domain_events import TaskCreated, TaskCompleted, TaskDeleted, TaskUpdated
from event_bus import EventBus


# ── Auth handlers (без аудиту для простоти) ───────────────────────────────────

class RegisterUserHandler:
    def __init__(self, user_repo: IUserRepository, hash_password_fn):
        self._user_repo = user_repo
        self._hash_fn = hash_password_fn

    def handle(self, cmd: RegisterUserCommand) -> int:
        if len(cmd.password) < 6:
            raise ValidationError("Пароль повинен бути не менше 6 символів")
        password_hash = self._hash_fn(cmd.password)
        user = UserFactory.create(cmd.email, password_hash, self._user_repo)
        saved = self._user_repo.save(user)
        return saved.id


class LoginUserHandler:
    def __init__(self, user_repo: IUserRepository, verify_fn, token_fn):
        self._user_repo = user_repo
        self._verify = verify_fn
        self._token = token_fn

    def handle(self, cmd: LoginUserCommand) -> str:
        user = self._user_repo.find_by_email(cmd.email.strip().lower())
        if not user or not self._verify(cmd.password, user.password_hash):
            raise ValidationError("Невірний email або пароль")
        return self._token(user.id)


# ── Task handlers — СИНХРОННИЙ варіант ───────────────────────────────────────

class CreateTaskHandlerSync:
    """Після створення завдання — синхронний виклик аудит-логу."""

    def __init__(self, task_repo: ITaskRepository, audit_log: IAuditLog):
        self._task_repo = task_repo
        self._audit = audit_log

    def handle(self, cmd: CreateTaskCommand) -> int:
        task = TaskFactory.create(cmd.user_id, cmd.title, cmd.description, cmd.deadline)
        saved = self._task_repo.save(task)

        # Синхронний виклик — в тому ж потоці
        try:
            self._audit.record(AuditEntry(
                user_id=cmd.user_id,
                action="task.created",
                entity_id=saved.id,
                details=f"Створено завдання: {cmd.title}",
            ))
        except Exception:
            pass  # Аудит не критичний — ігноруємо помилку

        return saved.id


class CompleteTaskHandlerSync:
    """Після виконання завдання — синхронний виклик аудит-логу."""

    def __init__(self, task_repo: ITaskRepository, audit_log: IAuditLog):
        self._task_repo = task_repo
        self._audit = audit_log

    def handle(self, cmd: CompleteTaskCommand) -> None:
        task = self._task_repo.find_by_id(cmd.task_id, cmd.user_id)
        if not task:
            raise NotFoundError("Завдання не знайдено")
        task.complete()
        self._task_repo.update(task)

        try:
            self._audit.record(AuditEntry(
                user_id=cmd.user_id,
                action="task.completed",
                entity_id=cmd.task_id,
                details=f"Виконано завдання: {task.title.value}",
            ))
        except Exception:
            pass


# ── Task handlers — АСИНХРОННИЙ варіант ──────────────────────────────────────

class CreateTaskHandlerAsync:
    """Після створення — публікує TaskCreated в EventBus (асинхронно)."""

    def __init__(self, task_repo: ITaskRepository, event_bus: EventBus):
        self._task_repo = task_repo
        self._bus = event_bus

    def handle(self, cmd: CreateTaskCommand) -> int:
        task = TaskFactory.create(cmd.user_id, cmd.title, cmd.description, cmd.deadline)
        saved = self._task_repo.save(task)

        # Публікуємо подію — основна операція не чекає на підписників
        self._bus.publish(TaskCreated(
            task_id=saved.id,
            user_id=cmd.user_id,
            title=cmd.title,
        ))

        return saved.id


class CompleteTaskHandlerAsync:
    """Після виконання — публікує TaskCompleted в EventBus (асинхронно)."""

    def __init__(self, task_repo: ITaskRepository, event_bus: EventBus):
        self._task_repo = task_repo
        self._bus = event_bus

    def handle(self, cmd: CompleteTaskCommand) -> None:
        task = self._task_repo.find_by_id(cmd.task_id, cmd.user_id)
        if not task:
            raise NotFoundError("Завдання не знайдено")
        task.complete()
        self._task_repo.update(task)

        self._bus.publish(TaskCompleted(
            task_id=cmd.task_id,
            user_id=cmd.user_id,
            title=task.title.value,
        ))


# ── Handlers без побічних ефектів (Update, Delete) ────────────────────────────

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


# ── Підписник на події для аудиту ─────────────────────────────────────────────

class AuditEventSubscriber:
    """
    Підписується на доменні події і записує їх в аудит-лог.
    Живе окремо від основних handlers — не знає про бізнес-логіку.
    """

    def __init__(self, audit_log: IAuditLog):
        self._audit = audit_log

    def on_task_created(self, event: TaskCreated) -> None:
        self._audit.record(AuditEntry(
            user_id=event.user_id,
            action="task.created",
            entity_id=event.task_id,
            details=f"Створено завдання: {event.title}",
        ))

    def on_task_completed(self, event: TaskCompleted) -> None:
        self._audit.record(AuditEntry(
            user_id=event.user_id,
            action="task.completed",
            entity_id=event.task_id,
            details=f"Виконано завдання: {event.title}",
        ))
