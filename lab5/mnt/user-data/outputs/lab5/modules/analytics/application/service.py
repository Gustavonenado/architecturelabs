"""
modules/analytics/application/service.py — сервіс аналітики.
Підписується на події Core через shared EventBus.
Використовує ACL для трансляції зовнішніх подій у свої моделі.
"""
from typing import Optional, List

from modules.analytics.acl.translator import CoreEventsTranslator
from modules.analytics.infrastructure.repository import AnalyticsRepository
from modules.analytics.public_api import UserStatsDTO, ActivityDTO

from shared.events import TaskCreatedEvent, TaskCompletedEvent, TaskDeletedEvent
from shared.event_bus import event_bus


class AnalyticsService:
    """
    Публічний фасад Analytics модуля.
    Читає власні проєкції — не звертається до Core напряму.
    """

    def __init__(self):
        self._repo = AnalyticsRepository()

    def get_user_stats(self, user_id: int) -> Optional[UserStatsDTO]:
        stats = self._repo.get_user_stats(user_id)
        if not stats:
            return UserStatsDTO(
                user_id=user_id, total_tasks=0, completed_tasks=0,
                deleted_tasks=0, completion_rate=0.0, last_activity_at=None
            )
        return UserStatsDTO(
            user_id=stats.user_id,
            total_tasks=stats.total_tasks,
            completed_tasks=stats.completed_tasks,
            deleted_tasks=stats.deleted_tasks,
            completion_rate=stats.completion_rate,
            last_activity_at=stats.last_activity_at.isoformat()
                if stats.last_activity_at else None,
        )

    def get_recent_activity(self, user_id: int) -> List[ActivityDTO]:
        activities = self._repo.get_recent_activity(user_id)
        return [ActivityDTO(
            task_id=a.task_id,
            action=a.action,
            title=a.title,
            occurred_at=a.occurred_at.isoformat(),
        ) for a in activities]


class AnalyticsEventHandler:
    """
    Підписник на інтеграційні події Core.
    Використовує ACL для трансляції — зовнішня модель не проникає далі.
    Eventual consistency: обробляється асинхронно після основної операції.
    """

    def __init__(self):
        self._repo = AnalyticsRepository()
        self._translator = CoreEventsTranslator()

    def on_task_created(self, event: TaskCreatedEvent) -> None:
        # ACL: транслюємо зовнішню подію у внутрішню модель
        activity = self._translator.from_task_created(event)
        self._repo.record_activity(activity)

    def on_task_completed(self, event: TaskCompletedEvent) -> None:
        activity = self._translator.from_task_completed(event)
        self._repo.record_activity(activity)

    def on_task_deleted(self, event: TaskDeletedEvent) -> None:
        activity = self._translator.from_task_deleted(event)
        self._repo.record_activity(activity)


def setup_analytics_subscribers():
    """Підписує Analytics на події Core через shared EventBus."""
    handler = AnalyticsEventHandler()
    event_bus.subscribe(TaskCreatedEvent, handler.on_task_created)
    event_bus.subscribe(TaskCompletedEvent, handler.on_task_completed)
    event_bus.subscribe(TaskDeletedEvent, handler.on_task_deleted)
