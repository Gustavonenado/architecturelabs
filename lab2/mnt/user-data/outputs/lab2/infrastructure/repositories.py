"""
infrastructure/repositories.py — реалізації репозиторіїв через SQLite.
Реалізують інтерфейси з domain/repositories.py.
"""
from typing import Optional, List
from datetime import datetime

from domain.entities import User, Task
from domain.repositories import IUserRepository, ITaskRepository
from infrastructure.database import db
from infrastructure.mapper import row_to_user, row_to_task


class SqliteUserRepository(IUserRepository):

    def find_by_email(self, email: str) -> Optional[User]:
        with db() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE email=?", (email,)
            ).fetchone()
            return row_to_user(row) if row else None

    def save(self, user: User) -> User:
        with db() as conn:
            conn.execute(
                "INSERT INTO users (email, password) VALUES (?, ?)",
                (user.email.value, user.password_hash)
            )
            row = conn.execute(
                "SELECT * FROM users WHERE email=?", (user.email.value,)
            ).fetchone()
            return row_to_user(row)


class SqliteTaskRepository(ITaskRepository):

    def find_by_id(self, task_id: int, user_id: int) -> Optional[Task]:
        with db() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE id=? AND user_id=?", (task_id, user_id)
            ).fetchone()
            return row_to_task(row) if row else None

    def find_all_by_user(self, user_id: int) -> List[Task]:
        with db() as conn:
            rows = conn.execute(
                "SELECT * FROM tasks WHERE user_id=? ORDER BY created_at DESC",
                (user_id,)
            ).fetchall()
            return [row_to_task(r) for r in rows]

    def save(self, task: Task) -> Task:
        with db() as conn:
            conn.execute(
                "INSERT INTO tasks (user_id, title, description, deadline) VALUES (?,?,?,?)",
                (
                    task.user_id,
                    task.title.value,
                    task.description,
                    task.deadline.value.isoformat() if task.deadline else None,
                )
            )
            row = conn.execute(
                "SELECT * FROM tasks WHERE id=last_insert_rowid()"
            ).fetchone()
            return row_to_task(row)

    def update(self, task: Task) -> Task:
        with db() as conn:
            conn.execute(
                """UPDATE tasks
                   SET title=?, description=?, deadline=?, status=?,
                       updated_at=datetime('now')
                   WHERE id=? AND user_id=?""",
                (
                    task.title.value,
                    task.description,
                    task.deadline.value.isoformat() if task.deadline else None,
                    task.status,
                    task.id,
                    task.user_id,
                )
            )
            row = conn.execute(
                "SELECT * FROM tasks WHERE id=?", (task.id,)
            ).fetchone()
            return row_to_task(row)

    def delete(self, task_id: int, user_id: int) -> None:
        with db() as conn:
            conn.execute(
                "DELETE FROM tasks WHERE id=? AND user_id=?", (task_id, user_id)
            )
