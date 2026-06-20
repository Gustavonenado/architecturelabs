"""
shared/event_bus.py — in-process Event Bus для міжмодульної комунікації.
"""
import threading
from typing import Callable, Dict, List, Any


class EventBus:
    def __init__(self):
        self._handlers: Dict[type, List[Callable]] = {}

    def subscribe(self, event_type: type, handler: Callable) -> None:
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    def publish(self, event: Any) -> None:
        """Асинхронна публікація — підписники в окремих потоках."""
        for handler in self._handlers.get(type(event), []):
            t = threading.Thread(target=self._safe_call, args=(handler, event), daemon=True)
            t.start()

    def publish_sync(self, event: Any) -> None:
        """Синхронна публікація — для тестів."""
        for handler in self._handlers.get(type(event), []):
            self._safe_call(handler, event)

    def _safe_call(self, handler: Callable, event: Any) -> None:
        try:
            handler(event)
        except Exception as e:
            print(f"[EventBus] Помилка підписника {handler.__qualname__}: {e}")


# Глобальний екземпляр — спільний для всіх модулів
event_bus = EventBus()
