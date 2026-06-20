"""
tests/test_application.py — юніт-тести use cases.
Репозиторії замінені фейковими — БД не потрібна.
"""
import unittest
from datetime import datetime, timedelta
from typing import Optional, List

from entities import User, Task, TaskStatus
from value_objects import Email, TaskTitle, Deadline
from errors import ValidationError, ConflictError, NotFoundError
from repositories import IUserRepository, ITaskRepository

from dto import (
    RegisterDTO, LoginDTO, CreateTaskDTO, UpdateTaskDTO
)
from use_cases import (
    RegisterUseCase, LoginUseCase,
    ListTasksUseCase, GetTaskUseCase, CreateTaskUseCase,
    UpdateTaskUseCase, DeleteTaskUseCase, CompleteTaskUseCase
)


# ── Fake repos ────────────────────────────────────────────────────────────────

class FakeUserRepository(IUserRepository):
    def __init__(self):
        self._store = {}
        self._id = 1

    def find_by_email(self, email: str) -> Optional[User]:
        return self._store.get(email)

    def save(self, user: User) -> User:
        user.id = self._id
        self._id += 1
        user.created_at = datetime.utcnow()
        self._store[user.email.value] = user
        return user


class FakeTaskRepository(ITaskRepository):
    def __init__(self):
        self._store = {}
        self._id = 1

    def find_by_id(self, task_id: int, user_id: int) -> Optional[Task]:
        t = self._store.get(task_id)
        return t if t and t.user_id == user_id else None

    def find_all_by_user(self, user_id: int) -> List[Task]:
        return [t for t in self._store.values() if t.user_id == user_id]

    def save(self, task: Task) -> Task:
        task.id = self._id
        self._id += 1
        task.created_at = datetime.utcnow()
        task.updated_at = datetime.utcnow()
        self._store[task.id] = task
        return task

    def update(self, task: Task) -> Task:
        task.updated_at = datetime.utcnow()
        self._store[task.id] = task
        return task

    def delete(self, task_id: int, user_id: int) -> None:
        self._store.pop(task_id, None)


def fake_hash(p): return f"hash:{p}"
def fake_verify(p, h): return h == f"hash:{p}"
def fake_token(uid): return f"token:{uid}"


# ── RegisterUseCase ───────────────────────────────────────────────────────────

class TestRegisterUseCase(unittest.TestCase):
    def setUp(self):
        self.repo = FakeUserRepository()
        self.uc = RegisterUseCase(self.repo, fake_hash)

    def test_register_ok(self):
        result = self.uc.execute(RegisterDTO("a@b.com", "pass123"))
        self.assertEqual(result.email, "a@b.com")
        self.assertIsNotNone(result.id)

    def test_short_password(self):
        with self.assertRaises(ValidationError):
            self.uc.execute(RegisterDTO("a@b.com", "123"))

    def test_invalid_email(self):
        with self.assertRaises(ValidationError):
            self.uc.execute(RegisterDTO("notanemail", "pass123"))

    def test_duplicate_email(self):
        self.uc.execute(RegisterDTO("a@b.com", "pass123"))
        with self.assertRaises(ConflictError):
            self.uc.execute(RegisterDTO("a@b.com", "pass123"))


# ── LoginUseCase ──────────────────────────────────────────────────────────────

class TestLoginUseCase(unittest.TestCase):
    def setUp(self):
        self.repo = FakeUserRepository()
        RegisterUseCase(self.repo, fake_hash).execute(RegisterDTO("a@b.com", "pass123"))
        self.uc = LoginUseCase(self.repo, fake_verify, fake_token)

    def test_login_ok(self):
        result = self.uc.execute(LoginDTO("a@b.com", "pass123"))
        self.assertIn("token:", result.access_token)

    def test_wrong_password(self):
        with self.assertRaises(ValidationError):
            self.uc.execute(LoginDTO("a@b.com", "wrong"))

    def test_unknown_user(self):
        with self.assertRaises(ValidationError):
            self.uc.execute(LoginDTO("x@b.com", "pass123"))


# ── Task Use Cases ────────────────────────────────────────────────────────────

class TestTaskUseCases(unittest.TestCase):
    def setUp(self):
        self.repo = FakeTaskRepository()
        self.user_id = 1

    def _create(self, title="Тест"):
        return CreateTaskUseCase(self.repo).execute(
            CreateTaskDTO(user_id=self.user_id, title=title)
        )

    def test_create_ok(self):
        result = self._create("Купити хліб")
        self.assertEqual(result.title, "Купити хліб")
        self.assertEqual(result.status, "todo")

    def test_create_empty_title(self):
        with self.assertRaises(ValidationError):
            self._create("")

    def test_create_past_deadline(self):
        with self.assertRaises(ValidationError):
            CreateTaskUseCase(self.repo).execute(
                CreateTaskDTO(self.user_id, "T", deadline=datetime(2000, 1, 1))
            )

    def test_list_tasks(self):
        self._create("T1")
        self._create("T2")
        result = ListTasksUseCase(self.repo).execute(self.user_id)
        self.assertEqual(len(result), 2)

    def test_list_isolation(self):
        self._create("Mine")
        result = ListTasksUseCase(self.repo).execute(user_id=999)
        self.assertEqual(result, [])

    def test_get_task(self):
        created = self._create()
        result = GetTaskUseCase(self.repo).execute(created.id, self.user_id)
        self.assertEqual(result.id, created.id)

    def test_get_not_found(self):
        with self.assertRaises(NotFoundError):
            GetTaskUseCase(self.repo).execute(999, self.user_id)

    def test_update_task(self):
        created = self._create("Старе")
        result = UpdateTaskUseCase(self.repo).execute(
            UpdateTaskDTO(created.id, self.user_id, "Нове")
        )
        self.assertEqual(result.title, "Нове")

    def test_update_not_found(self):
        with self.assertRaises(NotFoundError):
            UpdateTaskUseCase(self.repo).execute(
                UpdateTaskDTO(999, self.user_id, "X")
            )

    def test_delete_task(self):
        created = self._create()
        DeleteTaskUseCase(self.repo).execute(created.id, self.user_id)
        with self.assertRaises(NotFoundError):
            GetTaskUseCase(self.repo).execute(created.id, self.user_id)

    def test_delete_not_found(self):
        with self.assertRaises(NotFoundError):
            DeleteTaskUseCase(self.repo).execute(999, self.user_id)

    def test_complete_task(self):
        created = self._create()
        result = CompleteTaskUseCase(self.repo).execute(created.id, self.user_id)
        self.assertEqual(result.status, "done")

    def test_complete_twice(self):
        created = self._create()
        CompleteTaskUseCase(self.repo).execute(created.id, self.user_id)
        with self.assertRaises(ConflictError):
            CompleteTaskUseCase(self.repo).execute(created.id, self.user_id)


if __name__ == "__main__":
    unittest.main()
