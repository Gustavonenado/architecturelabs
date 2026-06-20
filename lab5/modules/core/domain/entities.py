"""
domain/entities.py — Entities з ідентичністю та бізнес-поведінкою (Rich Domain Model).
Не залежать від БД, HTTP, фреймворків.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from modules.core.domain.value_objects import Email, TaskTitle, Deadline
from modules.core.domain.errors import ValidationError, ConflictError


@dataclass
class User:
    """Користувач системи."""
    id: Optional[int]
    email: Email
    password_hash: str
    created_at: datetime = field(default_factory=datetime.utcnow)

    def __eq__(self, other):
        return isinstance(other, User) and self.id == other.id


class TaskStatus:
    TODO = "todo"
    DONE = "done"


@dataclass
class Task:
    """Завдання користувача — Rich Entity з бізнес-поведінкою."""
    id: Optional[int]
    user_id: int
    title: TaskTitle
    description: str
    status: str
    deadline: Optional[Deadline]
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def complete(self):
        """Позначити завдання як виконане."""
        if self.status == TaskStatus.DONE:
            raise ConflictError("Виконане завдання не можна змінити (вже done)")
        self.status = TaskStatus.DONE
        self.updated_at = datetime.utcnow()

    def update(self, title: TaskTitle, description: str, deadline: Optional[Deadline]):
        """Оновити дані завдання."""
        self.title = title
        self.description = description
        self.deadline = deadline
        self.updated_at = datetime.utcnow()

    def __eq__(self, other):
        return isinstance(other, Task) and self.id == other.id
