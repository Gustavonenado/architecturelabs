"""
tests/test_domain.py — юніт-тести домену.
БД немає, Flask немає — тільки чиста логіка.
Репозиторії замінені фейковими in-memory реалізаціями.
"""
import unittest
from datetime import datetime, timedelta
from typing import Optional, List

from errors import ValidationError, ConflictError, NotFoundError
from value_objects import Email, TaskTitle, Deadline
from entities import Task, User, TaskStatus
from factory import UserFactory, TaskFactory
from repositories import IUserRepository, ITaskRepository


# ── Fake in-memory репозиторії ────────────────────────────────────────────────

class FakeUserRepository(IUserRepository):
    def __init__(self):
        self._users = {}
        self._next_id = 1

    def find_by_email(self, email: str) -> Optional[User]:
        return self._users.get(email)

    def save(self, user: User) -> User:
        user.id = self._next_id
        self._next_id += 1
        self._users[user.email.value] = user
        return user


class FakeTaskRepository(ITaskRepository):
    def __init__(self):
        self._tasks = {}
        self._next_id = 1

    def find_by_id(self, task_id: int, user_id: int) -> Optional[Task]:
        t = self._tasks.get(task_id)
        return t if t and t.user_id == user_id else None

    def find_all_by_user(self, user_id: int) -> List[Task]:
        return [t for t in self._tasks.values() if t.user_id == user_id]

    def save(self, task: Task) -> Task:
        task.id = self._next_id
        self._next_id += 1
        self._tasks[task.id] = task
        return task

    def update(self, task: Task) -> Task:
        self._tasks[task.id] = task
        return task

    def delete(self, task_id: int, user_id: int) -> None:
        self._tasks.pop(task_id, None)


# ── Value Objects ─────────────────────────────────────────────────────────────

class TestEmail(unittest.TestCase):
    def test_valid(self):
        e = Email("User@Example.COM")
        self.assertEqual(e.value, "user@example.com")

    def test_invalid(self):
        with self.assertRaises(ValidationError):
            Email("notanemail")

    def test_equality(self):
        self.assertEqual(Email("a@b.com"), Email("A@B.COM"))


class TestTaskTitle(unittest.TestCase):
    def test_strips_spaces(self):
        self.assertEqual(TaskTitle("  Тест  ").value, "Тест")

    def test_empty(self):
        with self.assertRaises(ValidationError):
            TaskTitle("   ")

    def test_too_long(self):
        with self.assertRaises(ValidationError):
            TaskTitle("x" * 201)


class TestDeadline(unittest.TestCase):
    def test_future_ok(self):
        future = datetime.utcnow() + timedelta(days=1)
        d = Deadline(future)
        self.assertEqual(d.value, future)

    def test_past_fails(self):
        with self.assertRaises(ValidationError):
            Deadline(datetime(2000, 1, 1))


# ── Task entity ───────────────────────────────────────────────────────────────

class TestTaskEntity(unittest.TestCase):
    def _make_task(self):
        return Task(
            id=1, user_id=1,
            title=TaskTitle("Зробити"),
            description="",
            status=TaskStatus.TODO,
            deadline=None,
        )

    def test_complete(self):
        task = self._make_task()
        task.complete()
        self.assertEqual(task.status, TaskStatus.DONE)

    def test_complete_twice_fails(self):
        task = self._make_task()
        task.complete()
        with self.assertRaises(ConflictError):
            task.complete()

    def test_update(self):
        task = self._make_task()
        task.update(TaskTitle("Нова назва"), "опис", None)
        self.assertEqual(task.title.value, "Нова назва")


# ── UserFactory ───────────────────────────────────────────────────────────────

class TestUserFactory(unittest.TestCase):
    def setUp(self):
        self.repo = FakeUserRepository()

    def test_create_ok(self):
        user = UserFactory.create("a@b.com", "hash123", self.repo)
        self.assertEqual(user.email.value, "a@b.com")

    def test_invalid_email(self):
        with self.assertRaises(ValidationError):
            UserFactory.create("notanemail", "hash", self.repo)

    def test_duplicate_email(self):
        UserFactory.create("a@b.com", "hash", self.repo)
        self.repo.save(UserFactory.create.__func__ if False else
                       User(id=None, email=Email("a@b.com"), password_hash="h"))
        # Зберігаємо першого через репо напряму щоб не дублювати логіку
        repo2 = FakeUserRepository()
        u = UserFactory.create("dup@b.com", "h", repo2)
        repo2.save(u)
        with self.assertRaises(ConflictError):
            UserFactory.create("dup@b.com", "h", repo2)


# ── TaskFactory ───────────────────────────────────────────────────────────────

class TestTaskFactory(unittest.TestCase):
    def test_create_ok(self):
        task = TaskFactory.create(1, "Купити хліб", "", None)
        self.assertEqual(task.title.value, "Купити хліб")
        self.assertEqual(task.status, TaskStatus.TODO)

    def test_empty_title(self):
        with self.assertRaises(ValidationError):
            TaskFactory.create(1, "", "", None)

    def test_past_deadline(self):
        with self.assertRaises(ValidationError):
            TaskFactory.create(1, "Test", "", datetime(2000, 1, 1))

    def test_future_deadline_ok(self):
        future = datetime.utcnow() + timedelta(days=1)
        task = TaskFactory.create(1, "Test", "", future)
        self.assertIsNotNone(task.deadline)


if __name__ == "__main__":
    unittest.main()
