"""
test_integration.py — інтеграційні тести через Flask test client.
Запуск: python -m unittest tests/test_integration.py -v
"""
import os
import unittest
import json
from datetime import datetime, timedelta

os.environ["DB_PATH"] = "test_tasks_lab1.db"

from main import app, init_app
from database import init_db


def jdump(d):
    return json.dumps(d)


class BaseTest(unittest.TestCase):
    def setUp(self):
        os.environ["DB_PATH"] = "test_tasks_lab1.db"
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
        headers = self.auth(token) if token else {"Content-Type": "application/json"}
        return self.client.post(url, data=jdump(body), headers=headers)

    def get(self, url, token=None):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        return self.client.get(url, headers=headers)

    def put(self, url, body, token):
        return self.client.put(url, data=jdump(body), headers=self.auth(token))

    def delete(self, url, token):
        return self.client.delete(url, headers={"Authorization": f"Bearer {token}"})

    def patch(self, url, token):
        return self.client.patch(url, headers={"Authorization": f"Bearer {token}"})


# ── Auth ──────────────────────────────────────────────────────────────────────

class TestAuth(BaseTest):
    def test_register_success(self):
        r = self.post("/auth/register", {"email": "a@b.com", "password": "123456"})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.get_json()["email"], "a@b.com")

    def test_register_duplicate(self):
        self.post("/auth/register", {"email": "a@b.com", "password": "123456"})
        r = self.post("/auth/register", {"email": "a@b.com", "password": "123456"})
        self.assertEqual(r.status_code, 409)

    def test_register_invalid_email(self):
        r = self.post("/auth/register", {"email": "notanemail", "password": "123456"})
        self.assertEqual(r.status_code, 400)

    def test_register_short_password(self):
        r = self.post("/auth/register", {"email": "a@b.com", "password": "123"})
        self.assertEqual(r.status_code, 400)

    def test_login_success(self):
        self.post("/auth/register", {"email": "a@b.com", "password": "123456"})
        r = self.post("/auth/login", {"email": "a@b.com", "password": "123456"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("access_token", r.get_json())

    def test_login_wrong_password(self):
        self.post("/auth/register", {"email": "a@b.com", "password": "123456"})
        r = self.post("/auth/login", {"email": "a@b.com", "password": "wrong"})
        self.assertEqual(r.status_code, 401)

    def test_login_unknown_user(self):
        r = self.post("/auth/login", {"email": "nobody@b.com", "password": "123456"})
        self.assertEqual(r.status_code, 401)


# ── 401 protection ────────────────────────────────────────────────────────────

class TestProtectedEndpoints(BaseTest):
    def test_list_no_auth(self):
        self.assertEqual(self.get("/tasks").status_code, 401)

    def test_create_no_auth(self):
        self.assertEqual(self.post("/tasks", {"title": "x"}).status_code, 401)

    def test_get_no_auth(self):
        self.assertEqual(self.get("/tasks/1").status_code, 401)


# ── Tasks CRUD ────────────────────────────────────────────────────────────────

class TestTasks(BaseTest):
    def test_create_success(self):
        t = self.register_and_login()
        r = self.post("/tasks", {"title": "Купити хліб"}, token=t)
        self.assertEqual(r.status_code, 201)
        data = r.get_json()
        self.assertEqual(data["title"], "Купити хліб")
        self.assertEqual(data["status"], "todo")

    def test_create_empty_title(self):
        t = self.register_and_login()
        r = self.post("/tasks", {"title": "   "}, token=t)
        self.assertEqual(r.status_code, 400)

    def test_create_past_deadline(self):
        t = self.register_and_login()
        past = (datetime.utcnow() - timedelta(days=1)).isoformat()
        r = self.post("/tasks", {"title": "Task", "deadline": past}, token=t)
        self.assertEqual(r.status_code, 400)

    def test_list_tasks(self):
        t = self.register_and_login()
        self.post("/tasks", {"title": "Завдання 1"}, token=t)
        self.post("/tasks", {"title": "Завдання 2"}, token=t)
        r = self.get("/tasks", token=t)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.get_json()), 2)

    def test_tasks_isolation(self):
        t1 = self.register_and_login("u1@x.com", "pass1234")
        t2 = self.register_and_login("u2@x.com", "pass1234")
        self.post("/tasks", {"title": "User1 task"}, token=t1)
        r = self.get("/tasks", token=t2)
        self.assertEqual(r.get_json(), [])

    def test_get_task(self):
        t = self.register_and_login()
        task = self.post("/tasks", {"title": "Тест"}, token=t).get_json()
        r = self.get(f"/tasks/{task['id']}", token=t)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["title"], "Тест")

    def test_get_task_not_found(self):
        t = self.register_and_login()
        self.assertEqual(self.get("/tasks/999", token=t).status_code, 404)

    def test_get_task_other_user(self):
        t1 = self.register_and_login("u1@x.com", "pass1234")
        t2 = self.register_and_login("u2@x.com", "pass1234")
        task = self.post("/tasks", {"title": "Приватне"}, token=t1).get_json()
        self.assertEqual(self.get(f"/tasks/{task['id']}", token=t2).status_code, 404)

    def test_update_task(self):
        t = self.register_and_login()
        task = self.post("/tasks", {"title": "Старе"}, token=t).get_json()
        r = self.put(f"/tasks/{task['id']}", {"title": "Нове"}, token=t)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["title"], "Нове")

    def test_update_invalid_title(self):
        t = self.register_and_login()
        task = self.post("/tasks", {"title": "OK"}, token=t).get_json()
        r = self.put(f"/tasks/{task['id']}", {"title": ""}, token=t)
        self.assertEqual(r.status_code, 400)

    def test_delete_task(self):
        t = self.register_and_login()
        task = self.post("/tasks", {"title": "Видалити"}, token=t).get_json()
        r = self.delete(f"/tasks/{task['id']}", token=t)
        self.assertEqual(r.status_code, 204)
        self.assertEqual(self.get(f"/tasks/{task['id']}", token=t).status_code, 404)

    def test_delete_not_found(self):
        t = self.register_and_login()
        self.assertEqual(self.delete("/tasks/999", token=t).status_code, 404)

    def test_complete_task(self):
        t = self.register_and_login()
        task = self.post("/tasks", {"title": "Зробити"}, token=t).get_json()
        r = self.patch(f"/tasks/{task['id']}/complete", token=t)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["status"], "done")

    def test_complete_already_done(self):
        t = self.register_and_login()
        task = self.post("/tasks", {"title": "Вже виконане"}, token=t).get_json()
        self.patch(f"/tasks/{task['id']}/complete", token=t)
        r = self.patch(f"/tasks/{task['id']}/complete", token=t)
        self.assertEqual(r.status_code, 409)


if __name__ == "__main__":
    unittest.main()
