"""
events/domain_events.py — доменні події.
Іменовані в минулому часі, незмінні, містять достатньо контексту.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass(frozen=True)
class TaskCreated:
    task_id: int
    user_id: int
    title: str
    occurred_at: datetime = None

    def __post_init__(self):
        object.__setattr__(self, 'occurred_at', self.occurred_at or datetime.utcnow())


@dataclass(frozen=True)
class TaskCompleted:
    task_id: int
    user_id: int
    title: str
    occurred_at: datetime = None

    def __post_init__(self):
        object.__setattr__(self, 'occurred_at', self.occurred_at or datetime.utcnow())


@dataclass(frozen=True)
class TaskDeleted:
    task_id: int
    user_id: int
    occurred_at: datetime = None

    def __post_init__(self):
        object.__setattr__(self, 'occurred_at', self.occurred_at or datetime.utcnow())


@dataclass(frozen=True)
class TaskUpdated:
    task_id: int
    user_id: int
    new_title: str
    occurred_at: datetime = None

    def __post_init__(self):
        object.__setattr__(self, 'occurred_at', self.occurred_at or datetime.utcnow())
