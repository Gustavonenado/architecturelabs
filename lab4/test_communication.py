"""
tests/test_communication.py — тести синхронної та асинхронної комунікації.
"""
import time
import unittest
import threading
from datetime import datetime, timedelta
from typing import Optional, List

from entities import User, Task, TaskStatus
from value_objects import Email, TaskTitle, Deadline
from errors import ValidationError, ConflictError, NotFoundError
from repositories import IUserRepository, ITaskRepository

from cmd_commands import (
    CreateTaskCommand, CompleteTaskCommand, RegisterUserCommand
)
from cmd_handlers import (
    CreateTaskHandlerSync, CompleteTaskHandlerSync,
    CreateTaskHandlerAsync, CompleteTaskHandlerAsync,
    AuditEventSubscriber, RegisterUserHandler,
)
from audit_log import InMemoryAuditLog, FailingAuditLog, AuditEntry
from domain_events import TaskCreated, TaskCompleted
from event_bus import EventBus


# ── Fake repos ────────────────────────────────────────────────────────────────

class FakeUserRepo(IUserRepository):
    def __init__(self):
        self._store = {}
        self._id = 1

    def find_by_email(self, email):
        return self._store.get(email)

    def save(self, user):
        user.id = self._id
        self._id += 1
        user.created_at = datetime.utcnow()
        self._store[user.email.value] = user
        return user


class FakeTaskRepo(ITaskRepository):
    def __init__(self):
        self._store = {}
        self._id = 1

    def find_by_id(self, task_id, user_id):
        t = self._store.get(task_id)
        return t if t and t.user_id == user_id else None

    def find_all_by_user(self, user_id):
        return [t for t in self._store.values() if t.user_id == user_id]

    def save(self, task):
        task.id = self._id
        self._id += 1
        task.created_at = datetime.utcnow()
        task.updated_at = datetime.utcnow()
        self._store[task.id] = task
        return task

    def update(self, task):
        self._store[task.id] = task
        return task

    def delete(self, task_id, user_id):
        self._store.pop(task_id, None)


# ── Тести синхронної комунікації ──────────────────────────────────────────────

class TestSyncCommunication(unittest.TestCase):

    def test_audit_recorded_on_create(self):
        """Аудит записується синхронно після створення завдання."""
        audit = InMemoryAuditLog()
        handler = CreateTaskHandlerSync(FakeTaskRepo(), audit)
        handler.handle(CreateTaskCommand(1, "Тест"))
        self.assertEqual(len(audit.entries), 1)
        self.assertEqual(audit.entries[0].action, "task.created")

    def test_audit_recorded_on_complete(self):
        """Аудит записується після виконання завдання."""
        repo = FakeTaskRepo()
        audit = InMemoryAuditLog()
        task_id = CreateTaskHandlerSync(repo, audit).handle(CreateTaskCommand(1, "Тест"))
        audit.entries.clear()
        CompleteTaskHandlerSync(repo, audit).handle(CompleteTaskCommand(task_id, 1))
        self.assertEqual(len(audit.entries), 1)
        self.assertEqual(audit.entries[0].action, "task.completed")

    def test_failing_audit_does_not_break_main_operation(self):
        """Якщо аудит падає — основна операція все одно виконується."""
        repo = FakeTaskRepo()
        handler = CreateTaskHandlerSync(repo, FailingAuditLog())
        task_id = handler.handle(CreateTaskCommand(1, "Тест"))
        # Завдання створено незважаючи на збій аудиту
        self.assertIsNotNone(task_id)
        self.assertIsNotNone(repo.find_by_id(task_id, 1))

    def test_sync_audit_happens_in_same_thread(self):
        """Синхронний виклик відбувається в тому ж потоці."""
        audit_thread_ids = []

        class ThreadTrackingAudit(InMemoryAuditLog):
            def record(self, entry):
                audit_thread_ids.append(threading.current_thread().ident)
                super().record(entry)

        main_thread_id = threading.current_thread().ident
        handler = CreateTaskHandlerSync(FakeTaskRepo(), ThreadTrackingAudit())
        handler.handle(CreateTaskCommand(1, "Тест"))
        self.assertEqual(audit_thread_ids[0], main_thread_id)


# ── Тести асинхронної комунікації ─────────────────────────────────────────────

class TestAsyncCommunication(unittest.TestCase):

    def test_event_published_on_create(self):
        """Після створення завдання публікується подія TaskCreated."""
        bus = EventBus()
        received = []
        bus.subscribe(TaskCreated, lambda e: received.append(e))

        handler = CreateTaskHandlerAsync(FakeTaskRepo(), bus)
        handler.handle(CreateTaskCommand(1, "Тест"))

        time.sleep(0.1)  # Чекаємо асинхронного підписника
        self.assertEqual(len(received), 1)
        self.assertEqual(received[0].title, "Тест")

    def test_main_operation_does_not_wait_for_subscriber(self):
        """Основна операція завершується одразу, не чекаючи підписника."""
        bus = EventBus()
        subscriber_started = threading.Event()

        def slow_subscriber(event):
            subscriber_started.set()
            time.sleep(0.5)

        bus.subscribe(TaskCreated, slow_subscriber)
        handler = CreateTaskHandlerAsync(FakeTaskRepo(), bus)

        start = time.time()
        handler.handle(CreateTaskCommand(1, "Тест"))
        elapsed = time.time() - start

        # Основна операція завершилась швидко (< 0.1с), не чекаючи підписника (0.5с)
        self.assertLess(elapsed, 0.2)
        subscriber_started.wait(timeout=1.0)

    def test_failing_subscriber_does_not_break_main_operation(self):
        """Якщо підписник падає — основна операція не страждає."""
        bus = EventBus()
        bus.subscribe(TaskCreated, lambda e: (_ for _ in ()).throw(RuntimeError("Збій")))

        handler = CreateTaskHandlerAsync(FakeTaskRepo(), bus)
        task_id = handler.handle(CreateTaskCommand(1, "Тест"))
        self.assertIsNotNone(task_id)

    def test_async_subscriber_runs_in_different_thread(self):
        """Асинхронний підписник виконується в іншому потоці."""
        bus = EventBus()
        subscriber_thread_ids = []
        done = threading.Event()

        def track_thread(event):
            subscriber_thread_ids.append(threading.current_thread().ident)
            done.set()

        bus.subscribe(TaskCreated, track_thread)
        handler = CreateTaskHandlerAsync(FakeTaskRepo(), bus)
        handler.handle(CreateTaskCommand(1, "Тест"))

        done.wait(timeout=1.0)
        main_thread_id = threading.current_thread().ident
        self.assertNotEqual(subscriber_thread_ids[0], main_thread_id)

    def test_audit_subscriber_records_event(self):
        """AuditEventSubscriber записує подію в аудит-лог."""
        audit = InMemoryAuditLog()
        subscriber = AuditEventSubscriber(audit)
        bus = EventBus()
        bus.subscribe(TaskCreated, subscriber.on_task_created)

        handler = CreateTaskHandlerAsync(FakeTaskRepo(), bus)
        handler.handle(CreateTaskCommand(1, "Тест"))

        time.sleep(0.1)
        self.assertEqual(len(audit.entries), 1)
        self.assertEqual(audit.entries[0].action, "task.created")

    def test_event_is_immutable(self):
        """Подія незмінна після створення."""
        event = TaskCreated(task_id=1, user_id=1, title="Тест")
        with self.assertRaises((AttributeError, TypeError)):
            event.title = "Змінено"

    def test_complete_event_published(self):
        """Після виконання завдання публікується TaskCompleted."""
        repo = FakeTaskRepo()
        bus = EventBus()
        received = []
        bus.subscribe(TaskCompleted, lambda e: received.append(e))

        task_id = CreateTaskHandlerAsync(repo, bus).handle(CreateTaskCommand(1, "Тест"))
        time.sleep(0.05)

        CompleteTaskHandlerAsync(repo, bus).handle(CompleteTaskCommand(task_id, 1))
        time.sleep(0.1)

        completed = [e for e in received if isinstance(e, TaskCompleted)]
        self.assertEqual(len(completed), 1)


# ── Тест ідемпотентності ──────────────────────────────────────────────────────

class TestIdempotency(unittest.TestCase):

    def test_duplicate_event_handled_gracefully(self):
        """
        Якщо та сама подія доставлена двічі — аудит запише два рядки.
        Обробник НЕ ідемпотентний (це зафіксовано в аналізі як обмеження).
        """
        audit = InMemoryAuditLog()
        subscriber = AuditEventSubscriber(audit)
        event = TaskCreated(task_id=1, user_id=1, title="Тест")

        subscriber.on_task_created(event)
        subscriber.on_task_created(event)

        # Два записи — обробник не ідемпотентний
        self.assertEqual(len(audit.entries), 2)


if __name__ == "__main__":
    unittest.main()
