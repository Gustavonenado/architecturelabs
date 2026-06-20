"""
models.py — прості dataclass-об'єкти з бізнес-правилами.
Ніяких залежностей від FastAPI чи БД — тільки логіка.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_email(email: str) -> str:
    email = email.strip().lower()
    if not EMAIL_RE.match(email):
        raise ValueError(f"Невалідний email: {email}")
    return email


def validate_password(password: str) -> str:
    if len(password) < 6:
        raise ValueError("Пароль повинен бути не менше 6 символів")
    return password


def validate_title(title: str) -> str:
    title = title.strip()
    if not title:
        raise ValueError("Назва завдання не може бути порожньою")
    if len(title) > 200:
        raise ValueError("Назва завдання не може перевищувати 200 символів")
    return title


def validate_deadline(deadline: Optional[datetime]) -> Optional[datetime]:
    if deadline is not None and deadline <= datetime.utcnow():
        raise ValueError("Дедлайн не може бути в минулому")
    return deadline


@dataclass
class TaskData:
    """Бізнес-об'єкт завдання з інваріантами."""
    title: str
    deadline: Optional[datetime] = None
    description: str = ""

    def __post_init__(self):
        self.title = validate_title(self.title)
        self.deadline = validate_deadline(self.deadline)


VALID_STATUSES = {"todo", "done"}


def validate_status_transition(current: str, new: str):
    if current == "done":
        raise ValueError("Виконане завдання не можна змінити (вже done)")
    if new not in VALID_STATUSES:
        raise ValueError(f"Невідомий статус: {new}")
