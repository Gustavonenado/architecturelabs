"""
modules/analytics/acl/translator.py — Anti-Corruption Layer.
Транслює інтеграційні події Core у внутрішні моделі Analytics.
Зовнішня модель (shared events) не проникає далі цього файлу.
"""
from datetime import datetime

from shared.events import TaskCreatedEvent, TaskCompletedEvent, TaskDeletedEvent
from modules.analytics.domain.models import TaskActivity


class CoreEventsTranslator:
    """
    ACL між Core і Analytics.
    Analytics не знає про внутрішню структуру Core —
    тільки про публічні інтеграційні події.
    """

    @staticmethod
    def from_task_created(event: TaskCreatedEvent) -> TaskActivity:
        return TaskActivity(
            task_id=event.task_id,
            user_id=event.user_id,
            title=event.title,
            action="created",
            occurred_at=event.occurred_at or datetime.utcnow(),
        )

    @staticmethod
    def from_task_completed(event: TaskCompletedEvent) -> TaskActivity:
        return TaskActivity(
            task_id=event.task_id,
            user_id=event.user_id,
            title=event.title,
            action="completed",
            occurred_at=event.occurred_at or datetime.utcnow(),
        )

    @staticmethod
    def from_task_deleted(event: TaskDeletedEvent) -> TaskActivity:
        return TaskActivity(
            task_id=event.task_id,
            user_id=event.user_id,
            title="",  # deleted events не містять title
            action="deleted",
            occurred_at=event.occurred_at or datetime.utcnow(),
        )
