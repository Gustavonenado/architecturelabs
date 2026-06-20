"""
application/commands/commands.py — команди (наміри змінити стан).
Прості об'єкти з даними, без логіки.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass(frozen=True)
class RegisterUserCommand:
    email: str
    password: str


@dataclass(frozen=True)
class LoginUserCommand:
    email: str
    password: str


@dataclass(frozen=True)
class CreateTaskCommand:
    user_id: int
    title: str
    description: str = ""
    deadline: Optional[datetime] = None


@dataclass(frozen=True)
class UpdateTaskCommand:
    task_id: int
    user_id: int
    title: str
    description: str = ""
    deadline: Optional[datetime] = None


@dataclass(frozen=True)
class DeleteTaskCommand:
    task_id: int
    user_id: int


@dataclass(frozen=True)
class CompleteTaskCommand:
    task_id: int
    user_id: int
