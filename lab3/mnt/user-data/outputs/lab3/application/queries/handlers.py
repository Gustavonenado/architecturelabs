"""
application/queries/handlers.py — обробники запитів.
Читають напряму з БД, минаючи доменний шар — це нормально для CQS.
Повертають Read Models, а не доменні об'єкти.
"""
from typing import List, Optional

from domain.errors import NotFoundError
from application.queries.queries import (
    GetTaskQuery, ListTasksQuery, GetUserQuery,
    TaskReadModel, UserReadModel,
)


class GetTaskHandler:
    def __init__(self, db_fn):
        self._db = db_fn

    def handle(self, query: GetTaskQuery) -> TaskReadModel:
        with self._db() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE id=? AND user_id=?",
                (query.task_id, query.user_id)
            ).fetchone()
        if not row:
            raise NotFoundError("Завдання не знайдено")
        return _row_to_task_rm(row)


class ListTasksHandler:
    def __init__(self, db_fn):
        self._db = db_fn

    def handle(self, query: ListTasksQuery) -> List[TaskReadModel]:
        with self._db() as conn:
            if query.status:
                rows = conn.execute(
                    "SELECT * FROM tasks WHERE user_id=? AND status=? ORDER BY created_at DESC",
                    (query.user_id, query.status)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM tasks WHERE user_id=? ORDER BY created_at DESC",
                    (query.user_id,)
                ).fetchall()
        return [_row_to_task_rm(r) for r in rows]


class GetUserHandler:
    def __init__(self, db_fn):
        self._db = db_fn

    def handle(self, query: GetUserQuery) -> UserReadModel:
        with self._db() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE id=?", (query.user_id,)
            ).fetchone()
        if not row:
            raise NotFoundError("Користувача не знайдено")
        return UserReadModel(
            id=row["id"],
            email=row["email"],
            created_at=row["created_at"] or "",
        )


# ── Mapper: DB row → Read Model ───────────────────────────────────────────────

def _row_to_task_rm(row) -> TaskReadModel:
    return TaskReadModel(
        id=row["id"],
        user_id=row["user_id"],
        title=row["title"],
        description=row["description"],
        status=row["status"],
        deadline=row["deadline"],
        created_at=row["created_at"] or "",
        updated_at=row["updated_at"] or "",
        is_done=row["status"] == "done",
    )
