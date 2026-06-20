"""
application/queries/queries.py — запити та Read Models.
Запити не змінюють стан. Read Models оптимізовані під клієнта.
"""
from dataclasses import dataclass
from typing import Optional


# ── Запити ────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class GetTaskQuery:
    task_id: int
    user_id: int


@dataclass(frozen=True)
class ListTasksQuery:
    user_id: int
    status: Optional[str] = None  # фільтр за статусом (необов'язковий)


@dataclass(frozen=True)
class GetUserQuery:
    user_id: int


# ── Read Models (DTO для відповідей) ─────────────────────────────────────────

@dataclass
class TaskReadModel:
    """Оптимізована під клієнта модель завдання.
    Відрізняється від доменної Task: немає Value Objects,
    є зручні поля у вигляді рядків."""
    id: int
    user_id: int
    title: str
    description: str
    status: str
    deadline: Optional[str]
    created_at: str
    updated_at: str
    is_done: bool        # зручне поле, якого нема в доменній моделі


@dataclass
class UserReadModel:
    id: int
    email: str
    created_at: str
