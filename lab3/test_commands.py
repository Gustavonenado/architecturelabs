"""
tests/test_commands.py — юніт-тести команд.
БД немає, Flask немає. Репозиторії — фейкові in-memory.
Тестуємо поведінку: інваріанти, доменні помилки, виклики репозиторію.
"""
import unittest
from datetime import datetime, timedelta
from typing import Optional, List

from entities import User, Task, TaskStatus
from value_objects import Email, TaskTitle, Deadline
from errors import ValidationError, ConflictError, NotFoundError
from repositories import IUserRepository, ITaskRepository

from cmd_commands import (
    RegisterUserCommand, LoginUserCommand,
    CreateTaskCommand, UpdateTaskCommand,
    DeleteTaskCommand, CompleteTaskCommand,
)
from cmd_handlers import (
    RegisterUserHandler, LoginUserHandler,
    CreateTaskHandler, UpdateTaskHandler,
    DeleteTaskHandler, CompleteTaskHandler,
)


# ── Fake repos ────────────────────────────────────────────────────────────────

class FakeUserRepo(IUserRepository):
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


class FakeTaskRepo(ITaskRepository):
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
        self._store[task.id] = task
        return task

    def delete(self, task_id: int, user_id: int) -> None:
        self._store.pop(task_id, None)


def fake_hash(p): return f"hash:{p}"
def fake_verify(p, h): return h == f"hash:{p}"
def fake_token(uid): return f"token:{uid}"


# ── RegisterUserHandler ───────────────────────────────────────────────────────

class TestRegisterCommand(unittest.TestCase):
    def setUp(self):
        self.repo = FakeUserRepo()
        self.handler = RegisterUserHandler(self.repo, fake_hash)

    def test_register_ok(self):
        user_id = self.handler.handle(RegisterUserCommand("a@b.com", "pass123"))
        self.assertIsNotNone(user_id)

    def test_short_password(self):
        with self.assertRaises(ValidationError):
            self.handler.handle(RegisterUserCommand("a@b.com", "123"))

    def test_invalid_email(self):
        with self.assertRaises(ValidationError):
            self.handler.handle(RegisterUserCommand("bad", "pass123"))

    def test_duplicate_email(self):
        self.handler.handle(RegisterUserCommand("a@b.com", "pass123"))
        with self.assertRaises(ConflictError):
            self.handler.handle(RegisterUserCommand("a@b.com", "pass123"))


# ── LoginUserHandler ──────────────────────────────────────────────────────────

class TestLoginCommand(unittest.TestCase):
    def setUp(self):
        self.repo = FakeUserRepo()
        RegisterUserHandler(self.repo, fake_hash).handle(
            RegisterUserCommand("a@b.com", "pass123")
        )
        self.handler = LoginUserHandler(self.repo, fake_verify, fake_token)

    def test_login_ok(self):
        token = self.handler.handle(LoginUserCommand("a@b.com", "pass123"))
        self.assertIn("token:", token)

    def test_wrong_password(self):
        with self.assertRaises(ValidationError):
            self.handler.handle(LoginUserCommand("a@b.com", "wrong"))

    def test_unknown_user(self):
        with self.assertRaises(ValidationError):
            self.handler.handle(LoginUserCommand("x@b.com", "pass123"))


# ── CreateTaskHandler ─────────────────────────────────────────────────────────

class TestCreateTaskCommand(unittest.TestCase):
    def setUp(self):
        self.repo = FakeTaskRepo()
        self.handler = CreateTaskHandler(self.repo)

    def test_create_ok(self):
        task_id = self.handler.handle(CreateTaskCommand(1, "Купити хліб"))
        self.assertIsNotNone(task_id)

    def test_empty_title(self):
        with self.assertRaises(ValidationError):
            self.handler.handle(CreateTaskCommand(1, ""))

    def test_past_deadline(self):
        with self.assertRaises(ValidationError):
            self.handler.handle(
                CreateTaskCommand(1, "Test", deadline=datetime(2000, 1, 1))
            )

    def test_future_deadline_ok(self):
        future = datetime.utcnow() + timedelta(days=1)
        task_id = self.handler.handle(CreateTaskCommand(1, "Test", deadline=future))
        self.assertIsNotNone(task_id)


# ── UpdateTaskHandler ─────────────────────────────────────────────────────────

class TestUpdateTaskCommand(unittest.TestCase):
    def setUp(self):
        self.repo = FakeTaskRepo()
        self.task_id = CreateTaskHandler(self.repo).handle(
            CreateTaskCommand(1, "Старе")
        )

    def test_update_ok(self):
        UpdateTaskHandler(self.repo).handle(
            UpdateTaskCommand(self.task_id, 1, "Нове")
        )
        task = self.repo.find_by_id(self.task_id, 1)
        self.assertEqual(task.title.value, "Нове")

    def test_update_not_found(self):
        with self.assertRaises(NotFoundError):
            UpdateTaskHandler(self.repo).handle(UpdateTaskCommand(999, 1, "X"))

    def test_update_empty_title(self):
        with self.assertRaises(ValidationError):
            UpdateTaskHandler(self.repo).handle(
                UpdateTaskCommand(self.task_id, 1, "")
            )


# ── DeleteTaskHandler ─────────────────────────────────────────────────────────

class TestDeleteTaskCommand(unittest.TestCase):
    def setUp(self):
        self.repo = FakeTaskRepo()
        self.task_id = CreateTaskHandler(self.repo).handle(
            CreateTaskCommand(1, "Видалити")
        )

    def test_delete_ok(self):
        DeleteTaskHandler(self.repo).handle(DeleteTaskCommand(self.task_id, 1))
        self.assertIsNone(self.repo.find_by_id(self.task_id, 1))

    def test_delete_not_found(self):
        with self.assertRaises(NotFoundError):
            DeleteTaskHandler(self.repo).handle(DeleteTaskCommand(999, 1))


# ── CompleteTaskHandler ───────────────────────────────────────────────────────

class TestCompleteTaskCommand(unittest.TestCase):
    def setUp(self):
        self.repo = FakeTaskRepo()
        self.task_id = CreateTaskHandler(self.repo).handle(
            CreateTaskCommand(1, "Зробити")
        )

    def test_complete_ok(self):
        CompleteTaskHandler(self.repo).handle(CompleteTaskCommand(self.task_id, 1))
        task = self.repo.find_by_id(self.task_id, 1)
        self.assertEqual(task.status, TaskStatus.DONE)

    def test_complete_twice(self):
        CompleteTaskHandler(self.repo).handle(CompleteTaskCommand(self.task_id, 1))
        with self.assertRaises(ConflictError):
            CompleteTaskHandler(self.repo).handle(CompleteTaskCommand(self.task_id, 1))

    def test_complete_not_found(self):
        with self.assertRaises(NotFoundError):
            CompleteTaskHandler(self.repo).handle(CompleteTaskCommand(999, 1))


if __name__ == "__main__":
    unittest.main()
