"""
shared/events.py — інтеграційні події між модулями.
Іменовані в минулому часі, незмінні, містять достатньо контексту.
Це публічний контракт між модулями — змінювати обережно.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass(frozen=True)
class TaskCreatedEvent:
    task_id: int
    user_id: int
    title: str
    occurred_at: datetime = None

    def __post_init__(self):
        object.__setattr__(self, 'occurred_at', self.occurred_at or datetime.utcnow())


@dataclass(frozen=True)
class TaskCompletedEvent:
    task_id: int
    user_id: int
    title: str
    occurred_at: datetime = None

    def __post_init__(self):
        object.__setattr__(self, 'occurred_at', self.occurred_at or datetime.utcnow())


@dataclass(frozen=True)
class TaskDeletedEvent:
    task_id: int
    user_id: int
    occurred_at: datetime = None

    def __post_init__(self):
        object.__setattr__(self, 'occurred_at', self.occurred_at or datetime.utcnow())
