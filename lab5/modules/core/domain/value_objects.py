"""
domain/value_objects.py — Value Objects без ідентичності.
Не залежать від БД, HTTP, фреймворків.
"""
import re
from datetime import datetime
from typing import Optional

from modules.core.domain.errors import ValidationError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class Email:
    """Email як Value Object — завжди валідний."""

    def __init__(self, value: str):
        value = value.strip().lower()
        if not EMAIL_RE.match(value):
            raise ValidationError(f"Невалідний email: {value}")
        self._value = value

    @property
    def value(self) -> str:
        return self._value

    def __eq__(self, other):
        return isinstance(other, Email) and self._value == other._value

    def __repr__(self):
        return f"Email({self._value})"


class TaskTitle:
    """Назва завдання як Value Object."""

    def __init__(self, value: str):
        value = value.strip()
        if not value:
            raise ValidationError("Назва завдання не може бути порожньою")
        if len(value) > 200:
            raise ValidationError("Назва завдання не може перевищувати 200 символів")
        self._value = value

    @property
    def value(self) -> str:
        return self._value

    def __eq__(self, other):
        return isinstance(other, TaskTitle) and self._value == other._value

    def __repr__(self):
        return f"TaskTitle({self._value})"


class Deadline:
    """Дедлайн як Value Object — завжди в майбутньому."""

    def __init__(self, value: datetime):
        if value <= datetime.utcnow():
            raise ValidationError("Дедлайн не може бути в минулому")
        self._value = value

    @property
    def value(self) -> datetime:
        return self._value

    def __eq__(self, other):
        return isinstance(other, Deadline) and self._value == other._value

    def __repr__(self):
        return f"Deadline({self._value})"
