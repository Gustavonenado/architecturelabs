"""
tests/test_modules.py — тести модульного моноліту.
Перевіряємо ізоляцію, ACL, eventual consistency.
"""
import os
import time
import unittest
import json
from datetime import datetime

os.environ["DB_PATH"] = "test_lab5.db"

from modules.core.infrastructure.database import init_db
from modules.core.application.service import CoreService
from modules.core.public_api import RegisterRequest, LoginRequest, CreateTaskRequest
from modules.core.domain.errors import ValidationError, ConflictError, NotFoundError

from modules.analytics.application.service import AnalyticsService, AnalyticsEventHandler
from modules.analytics.acl.translator import CoreEventsTranslator
from modules.analytics.domain.models import UserStats

from shared.events import TaskCreatedEvent, TaskCompletedEvent, TaskDeletedEvent
from shared.event_bus import EventBus


class BaseTest(unittest.TestCase):
    def setUp(self):
        db_path = os.environ["DB_PATH"]
        if os.path.exists(db_path):
            os.remove(db_path)
        init_db()

    def tearDown(self):
        import time
        time.sleep(0.1)
        db_path = os.environ["DB_PATH"]
        try:
            if os.path.exists(db_path):
                os.remove(db_path)
        except PermissionError:
            pass


# ── Тести Core модуля ─────────────────────────────────────────────────────────

class TestCoreModule(BaseTest):
    def setUp(self):
        super().setUp()
        self.core = CoreService()
        self.core.register(RegisterRequest("user@test.com", "pass1234"))

    def test_register_ok(self):
        user = self.core.register(RegisterRequest("new@test.com", "pass1234"))
        self.assertEqual(user.email, "new@test.com")

    def test_register_duplicate(self):
        with self.assertRaises(ConflictError):
            self.core.register(RegisterRequest("user@test.com", "pass1234"))

    def test_login_ok(self):
        token = self.core.login(LoginRequest("user@test.com", "pass1234"))
        self.assertIsNotNone(token.access_token)

    def test_create_task(self):
        task = self.core.create_task(CreateTaskRequest(1, "Тест"))
        self.assertEqual(task.title, "Тест")
        self.assertEqual(task.status, "todo")

    def test_complete_task(self):
        task = self.core.create_task(CreateTaskRequest(1, "Тест"))
        completed = self.core.complete_task(task.id, 1)
        self.assertEqual(completed.status, "done")

    def test_complete_twice_fails(self):
        task = self.core.create_task(CreateTaskRequest(1, "Тест"))
        self.core.complete_task(task.id, 1)
        with self.assertRaises(ConflictError):
            self.core.complete_task(task.id, 1)

    def test_delete_task(self):
        task = self.core.create_task(CreateTaskRequest(1, "Тест"))
        self.core.delete_task(task.id, 1)
        with self.assertRaises(NotFoundError):
            self.core.get_task(task.id, 1)


# ── Тести ACL ─────────────────────────────────────────────────────────────────

class TestACL(unittest.TestCase):
    """ACL транслює зовнішні події у внутрішні моделі Analytics."""

    def test_translate_task_created(self):
        event = TaskCreatedEvent(task_id=1, user_id=2, title="Тест")
        activity = CoreEventsTranslator.from_task_created(event)
        self.assertEqual(activity.task_id, 1)
        self.assertEqual(activity.user_id, 2)
        self.assertEqual(activity.action, "created")
        self.assertEqual(activity.title, "Тест")

    def test_translate_task_completed(self):
        event = TaskCompletedEvent(task_id=1, user_id=2, title="Тест")
        activity = CoreEventsTranslator.from_task_completed(event)
        self.assertEqual(activity.action, "completed")

    def test_translate_task_deleted(self):
        event = TaskDeletedEvent(task_id=1, user_id=2)
        activity = CoreEventsTranslator.from_task_deleted(event)
        self.assertEqual(activity.action, "deleted")
        self.assertEqual(activity.title, "")  # deleted не містить title

    def test_external_model_not_used_in_analytics(self):
        """Analytics не знає про внутрішні класи Core."""
        # ACL повертає TaskActivity — внутрішню модель Analytics
        from modules.analytics.domain.models import TaskActivity
        event = TaskCreatedEvent(task_id=1, user_id=1, title="X")
        result = CoreEventsTranslator.from_task_created(event)
        self.assertIsInstance(result, TaskActivity)


# ── Тести Analytics + Eventual Consistency ────────────────────────────────────

class TestAnalyticsEventualConsistency(BaseTest):
    def test_stats_eventually_consistent(self):
        """
        Strong consistency: завдання створено в Core одразу.
        Eventual consistency: аналітика оновлюється асинхронно.
        """
        bus = EventBus()
        handler = AnalyticsEventHandler()
        bus.subscribe(TaskCreatedEvent, handler.on_task_created)

        # Публікуємо подію асинхронно
        bus.publish(TaskCreatedEvent(task_id=1, user_id=1, title="Тест"))

        # Одразу після публікації — аналітика може ще не оновитись
        # (це і є eventual consistency)
        time.sleep(0.2)  # чекаємо

        # Тепер дані мають з'явитись
        analytics = AnalyticsService()
        stats = analytics.get_user_stats(1)
        self.assertEqual(stats.total_tasks, 1)

    def test_completion_rate_calculation(self):
        """UserStats правильно рахує completion_rate."""
        stats = UserStats(user_id=1, total_tasks=4, completed_tasks=2)
        self.assertEqual(stats.completion_rate, 50.0)

    def test_zero_completion_rate(self):
        stats = UserStats(user_id=1, total_tasks=0, completed_tasks=0)
        self.assertEqual(stats.completion_rate, 0.0)

    def test_full_flow_analytics(self):
        """Повний цикл: Core операції → події → аналітика."""
        bus = EventBus()
        handler = AnalyticsEventHandler()
        bus.subscribe(TaskCreatedEvent, handler.on_task_created)
        bus.subscribe(TaskCompletedEvent, handler.on_task_completed)
        bus.subscribe(TaskDeletedEvent, handler.on_task_deleted)

        bus.publish_sync(TaskCreatedEvent(task_id=1, user_id=1, title="T1"))
        bus.publish_sync(TaskCreatedEvent(task_id=2, user_id=1, title="T2"))
        bus.publish_sync(TaskCompletedEvent(task_id=1, user_id=1, title="T1"))
        bus.publish_sync(TaskDeletedEvent(task_id=2, user_id=1))

        analytics = AnalyticsService()
        stats = analytics.get_user_stats(1)
        self.assertEqual(stats.total_tasks, 2)
        self.assertEqual(stats.completed_tasks, 1)
        self.assertEqual(stats.deleted_tasks, 1)
        self.assertEqual(stats.completion_rate, 50.0)

    def test_module_isolation(self):
        """Analytics не імпортує внутрішні класи Core."""
        import modules.analytics.application.service as svc
        source = open(svc.__file__, encoding='utf-8').read()
        # Аналітика не повинна імпортувати внутрішні класи Core
        self.assertNotIn('from modules.core.domain.entities', source)
        self.assertNotIn('from modules.core.domain.repositories', source)


# ── Інтеграційні тести через HTTP ────────────────────────────────────────────

class TestHTTPIntegration(BaseTest):
    def setUp(self):
        super().setUp()
        from presentation.main import app, setup_analytics_subscribers
        setup_analytics_subscribers()
        self.client = app.test_client()

    def _register_login(self, email="t@t.com", password="pass1234"):
        self.client.post("/auth/register",
            data=json.dumps({"email": email, "password": password}),
            content_type="application/json")
        r = self.client.post("/auth/login",
            data=json.dumps({"email": email, "password": password}),
            content_type="application/json")
        return r.get_json()["access_token"]

    def _auth(self, token):
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    def test_create_and_get_task(self):
        t = self._register_login()
        r = self.client.post("/tasks",
            data=json.dumps({"title": "Тест"}),
            headers=self._auth(t))
        self.assertEqual(r.status_code, 201)

    def test_analytics_stats_endpoint(self):
        t = self._register_login()
        self.client.post("/tasks",
            data=json.dumps({"title": "T1"}), headers=self._auth(t))
        time.sleep(0.3)
        r = self.client.get("/analytics/stats", headers={"Authorization": f"Bearer {t}"})
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertIn("total_tasks", data)
        self.assertIn("completion_rate", data)

    def test_analytics_activity_endpoint(self):
        t = self._register_login()
        self.client.post("/tasks",
            data=json.dumps({"title": "T1"}), headers=self._auth(t))
        time.sleep(0.3)
        r = self.client.get("/analytics/activity", headers={"Authorization": f"Bearer {t}"})
        self.assertEqual(r.status_code, 200)

    def test_no_auth_returns_401(self):
        self.assertEqual(self.client.get("/tasks").status_code, 401)
        self.assertEqual(self.client.get("/analytics/stats").status_code, 401)


if __name__ == "__main__":
    unittest.main()
