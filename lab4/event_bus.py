"""
events/event_bus.py — простий in-process Event Bus.
Handler публікує подію → підписники отримують і обробляють незалежно.
Основна операція не чекає на підписників.
"""
import threading
from typing import Callable, Dict, List, Type, Any


class EventBus:
    def __init__(self):
        self._handlers: Dict[type, List[Callable]] = {}

    def subscribe(self, event_type: type, handler: Callable) -> None:
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    def publish(self, event: Any) -> None:
        """
        Публікує подію асинхронно — у окремому потоці.
        Основна операція завершується одразу, не чекаючи підписників.
        """
        handlers = self._handlers.get(type(event), [])
        for handler in handlers:
            t = threading.Thread(target=self._safe_call, args=(handler, event), daemon=True)
            t.start()

    def publish_sync(self, event: Any) -> None:
        """Синхронна публікація — для порівняння і тестів."""
        handlers = self._handlers.get(type(event), [])
        for handler in handlers:
            self._safe_call(handler, event)

    def _safe_call(self, handler: Callable, event: Any) -> None:
        try:
            handler(event)
        except Exception as e:
            # Помилка підписника не впливає на основну операцію
            print(f"[EventBus] Помилка підписника {handler}: {e}")


# Глобальний екземпляр
event_bus = EventBus()
