"""
tests/test_queries.py — інтеграційні тести запитів через HTTP.
Тестуємо результат: правильні поля, фільтрація, ізоляція.
Працюють з реальною БД.
"""
import os
import unittest
import json
from datetime import datetime, timedelta

os.environ["DB_PATH"] = "test_lab3.db"

from main import app
from database import init_db


def jdump(d): return json.dumps(d)


class BaseTest(unittest.TestCase):
    def setUp(self):
        db_path = os.environ["DB_PATH"]
        if os.path.exists(db_path):
            os.remove(db_path)
        init_db()
        self.client = app.test_client()

    def tearDown(self):
        db_path = os.environ["DB_PATH"]
        if os.path.exists(db_path):
            os.remove(db_path)

    def register_and_login(self, email="test@test.com", password="pass1234"):
        self.client.post("/auth/register",
            data=jdump({"email": email, "password": password}),
            content_type="application/json")
        r = self.client.post("/auth/login",
            data=jdump({"email": email, "password": password}),
            content_type="application/json")
        return r.get_json()["access_token"]

    def auth(self, token):
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    def post(self, url, body, token=None):
        h = self.auth(token) if token else {"Content-Type": "application/json"}
        return self.client.post(url, data=jdump(body), headers=h)

    def get(self, url, token=None):
        h = {"Authorization": f"Bearer {token}"} if token else {}
        return self.client.get(url, headers=h)

    def put(self, url, body, token):
        return self.client.put(url, data=jdump(body), headers=self.auth(token))

    def delete(self, url, token):
        return self.client.delete(url, headers={"Authorization": f"Bearer {token}"})

    def patch(self, url, token):
        return self.client.patch(url, headers={"Authorization": f"Bearer {token}"})


# ── Auth ──────────────────────────────────────────────────────────────────────

class TestAuthCommands(BaseTest):
    def test_register_ok(self):
        r = self.post("/auth/register", {"email": "a@b.com", "password": "123456"})
        self.assertEqual(r.status_code, 201)

    def test_register_duplicate(self):
        self.post("/auth/register", {"email": "a@b.com", "password": "123456"})
        r = self.post("/auth/register", {"email": "a@b.com", "password": "123456"})
        self.assertEqual(r.status_code, 409)

    def test_register_invalid_email(self):
        r = self.post("/auth/register", {"email": "bad", "password": "123456"})
        self.assertEqual(r.status_code, 400)

    def test_login_ok(self):
        self.post("/auth/register", {"email": "a@b.com", "password": "123456"})
        r = self.post("/auth/login", {"email": "a@b.com", "password": "123456"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("access_token", r.get_json())

    def test_login_wrong(self):
        self.post("/auth/register", {"email": "a@b.com", "password": "123456"})
        r = self.post("/auth/login", {"email": "a@b.com", "password": "wrong"})
        self.assertEqual(r.status_code, 400)


# ── Query: GET /tasks ─────────────────────────────────────────────────────────

class TestListTasksQuery(BaseTest):
    def test_returns_correct_fields(self):
        """Read Model повертає всі потрібні поля включно з is_done."""
        t = self.register_and_login()
        self.post("/tasks", {"title": "Тест"}, token=t)
        r = self.get("/tasks", token=t)
        self.assertEqual(r.status_code, 200)
        task = r.get_json()[0]
        # Перевіряємо поля Read Model
        for field in ["id", "title", "status", "is_done", "created_at"]:
            self.assertIn(field, task)

    def test_is_done_false_for_new_task(self):
        t = self.register_and_login()
        self.post("/tasks", {"title": "Нове"}, token=t)
        task = self.get("/tasks", token=t).get_json()[0]
        self.assertFalse(task["is_done"])

    def test_is_done_true_after_complete(self):
        t = self.register_and_login()
        task = self.post("/tasks", {"title": "X"}, token=t).get_json()
        self.patch(f"/tasks/{task['id']}/complete", token=t)
        tasks = self.get("/tasks", token=t).get_json()
        self.assertTrue(tasks[0]["is_done"])

    def test_filter_by_status_done(self):
        t = self.register_and_login()
        t1 = self.post("/tasks", {"title": "T1"}, token=t).get_json()
        self.post("/tasks", {"title": "T2"}, token=t)
        self.patch(f"/tasks/{t1['id']}/complete", token=t)
        r = self.client.get("/tasks?status=done",
                            headers={"Authorization": f"Bearer {t}"})
        self.assertEqual(len(r.get_json()), 1)

    def test_filter_by_status_todo(self):
        t = self.register_and_login()
        t1 = self.post("/tasks", {"title": "T1"}, token=t).get_json()
        self.post("/tasks", {"title": "T2"}, token=t)
        self.patch(f"/tasks/{t1['id']}/complete", token=t)
        r = self.client.get("/tasks?status=todo",
                            headers={"Authorization": f"Bearer {t}"})
        self.assertEqual(len(r.get_json()), 1)

    def test_isolation(self):
        t1 = self.register_and_login("u1@x.com", "pass1234")
        t2 = self.register_and_login("u2@x.com", "pass1234")
        self.post("/tasks", {"title": "Mine"}, token=t1)
        self.assertEqual(self.get("/tasks", token=t2).get_json(), [])

    def test_no_auth(self):
        self.assertEqual(self.get("/tasks").status_code, 401)


# ── Query: GET /tasks/{id} ────────────────────────────────────────────────────

class TestGetTaskQuery(BaseTest):
    def test_get_ok(self):
        t = self.register_and_login()
        task = self.post("/tasks", {"title": "Тест"}, token=t).get_json()
        r = self.get(f"/tasks/{task['id']}", token=t)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["title"], "Тест")

    def test_not_found(self):
        t = self.register_and_login()
        self.assertEqual(self.get("/tasks/999", token=t).status_code, 404)

    def test_other_user(self):
        t1 = self.register_and_login("u1@x.com", "pass1234")
        t2 = self.register_and_login("u2@x.com", "pass1234")
        task = self.post("/tasks", {"title": "X"}, token=t1).get_json()
        self.assertEqual(self.get(f"/tasks/{task['id']}", token=t2).status_code, 404)


# ── Commands via HTTP ─────────────────────────────────────────────────────────

class TestTaskCommands(BaseTest):
    def test_create_ok(self):
        t = self.register_and_login()
        r = self.post("/tasks", {"title": "Купити хліб"}, token=t)
        self.assertEqual(r.status_code, 201)

    def test_create_empty_title(self):
        t = self.register_and_login()
        self.assertEqual(self.post("/tasks", {"title": ""}, token=t).status_code, 400)

    def test_create_past_deadline(self):
        t = self.register_and_login()
        past = (datetime.utcnow() - timedelta(days=1)).isoformat()
        r = self.post("/tasks", {"title": "T", "deadline": past}, token=t)
        self.assertEqual(r.status_code, 400)

    def test_update_ok(self):
        t = self.register_and_login()
        task = self.post("/tasks", {"title": "Старе"}, token=t).get_json()
        r = self.put(f"/tasks/{task['id']}", {"title": "Нове"}, token=t)
        self.assertEqual(r.get_json()["title"], "Нове")

    def test_delete_ok(self):
        t = self.register_and_login()
        task = self.post("/tasks", {"title": "X"}, token=t).get_json()
        self.assertEqual(self.delete(f"/tasks/{task['id']}", token=t).status_code, 204)
        self.assertEqual(self.get(f"/tasks/{task['id']}", token=t).status_code, 404)

    def test_complete_ok(self):
        t = self.register_and_login()
        task = self.post("/tasks", {"title": "X"}, token=t).get_json()
        r = self.patch(f"/tasks/{task['id']}/complete", token=t)
        self.assertEqual(r.get_json()["status"], "done")

    def test_complete_twice(self):
        t = self.register_and_login()
        task = self.post("/tasks", {"title": "X"}, token=t).get_json()
        self.patch(f"/tasks/{task['id']}/complete", token=t)
        self.assertEqual(
            self.patch(f"/tasks/{task['id']}/complete", token=t).status_code, 409
        )


if __name__ == "__main__":
    unittest.main()
