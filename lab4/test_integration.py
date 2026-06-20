"""
tests/test_integration.py — інтеграційні тести через HTTP.
"""
import os
import unittest
import json
from datetime import datetime, timedelta

os.environ["DB_PATH"] = "test_lab4.db"
os.environ["COMM_MODE"] = "async"

from main import app, setup_subscribers
from database import init_db


def jdump(d): return json.dumps(d)


class BaseTest(unittest.TestCase):
    def setUp(self):
        db_path = os.environ["DB_PATH"]
        if os.path.exists(db_path):
            os.remove(db_path)
        init_db()
        setup_subscribers()
        self.client = app.test_client()

    def tearDown(self):
        import time
        time.sleep(0.3)
        db_path = os.environ["DB_PATH"]
        try:
            if os.path.exists(db_path):
                os.remove(db_path)
        except PermissionError:
            pass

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


class TestAPI(BaseTest):
    def test_register_ok(self):
        r = self.post("/auth/register", {"email": "a@b.com", "password": "123456"})
        self.assertEqual(r.status_code, 201)

    def test_register_duplicate(self):
        self.post("/auth/register", {"email": "a@b.com", "password": "123456"})
        r = self.post("/auth/register", {"email": "a@b.com", "password": "123456"})
        self.assertEqual(r.status_code, 409)

    def test_no_auth(self):
        self.assertEqual(self.get("/tasks").status_code, 401)

    def test_create_task(self):
        t = self.register_and_login()
        r = self.post("/tasks", {"title": "Тест"}, token=t)
        self.assertEqual(r.status_code, 201)
        self.assertIn("is_done", r.get_json())

    def test_create_empty_title(self):
        t = self.register_and_login()
        self.assertEqual(self.post("/tasks", {"title": ""}, token=t).status_code, 400)

    def test_list_tasks(self):
        t = self.register_and_login()
        self.post("/tasks", {"title": "T1"}, token=t)
        self.post("/tasks", {"title": "T2"}, token=t)
        r = self.get("/tasks", token=t)
        self.assertEqual(len(r.get_json()), 2)

    def test_complete_task(self):
        t = self.register_and_login()
        task = self.post("/tasks", {"title": "X"}, token=t).get_json()
        r = self.client.patch(f"/tasks/{task['id']}/complete",
                              headers={"Authorization": f"Bearer {t}"})
        self.assertEqual(r.get_json()["status"], "done")

    def test_complete_twice(self):
        t = self.register_and_login()
        task = self.post("/tasks", {"title": "X"}, token=t).get_json()
        self.client.patch(f"/tasks/{task['id']}/complete",
                          headers={"Authorization": f"Bearer {t}"})
        r = self.client.patch(f"/tasks/{task['id']}/complete",
                              headers={"Authorization": f"Bearer {t}"})
        self.assertEqual(r.status_code, 409)

    def test_delete_task(self):
        t = self.register_and_login()
        task = self.post("/tasks", {"title": "X"}, token=t).get_json()
        r = self.delete(f"/tasks/{task['id']}", token=t)
        self.assertEqual(r.status_code, 204)

    def test_filter_by_status(self):
        t = self.register_and_login()
        task = self.post("/tasks", {"title": "T1"}, token=t).get_json()
        self.post("/tasks", {"title": "T2"}, token=t)
        self.client.patch(f"/tasks/{task['id']}/complete",
                          headers={"Authorization": f"Bearer {t}"})
        r = self.client.get("/tasks?status=done",
                            headers={"Authorization": f"Bearer {t}"})
        self.assertEqual(len(r.get_json()), 1)


if __name__ == "__main__":
    unittest.main()
