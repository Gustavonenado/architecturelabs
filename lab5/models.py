"""
modules/analytics/domain/models.py — власні моделі аналітичного контексту.
НЕ використовує моделі Core — це окремий bounded context.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict


@dataclass
class UserStats:
    """
    Статистика активності користувача — власна модель аналітики.
    Не є копією User з Core, містить агреговані метрики.
    """
    user_id: int
    total_tasks: int = 0
    completed_tasks: int = 0
    deleted_tasks: int = 0
    last_activity_at: datetime = None

    @property
    def completion_rate(self) -> float:
        if self.total_tasks == 0:
            return 0.0
        return round(self.completed_tasks / self.total_tasks * 100, 1)

    def record_task_created(self, occurred_at: datetime):
        self.total_tasks += 1
        self.last_activity_at = occurred_at

    def record_task_completed(self, occurred_at: datetime):
        self.completed_tasks += 1
        self.last_activity_at = occurred_at

    def record_task_deleted(self, occurred_at: datetime):
        self.deleted_tasks += 1
        self.last_activity_at = occurred_at


@dataclass
class TaskActivity:
    """Запис активності по завданню — для аналітики."""
    task_id: int
    user_id: int
    title: str
    action: str      # "created", "completed", "deleted"
    occurred_at: datetime
