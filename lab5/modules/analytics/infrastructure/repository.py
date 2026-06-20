"""
modules/analytics/infrastructure/repository.py — репозиторій аналітики.
Власна таблиця в БД, незалежна від таблиць Core.
"""
import sqlite3
import os
from typing import Optional, List
from datetime import datetime

from modules.analytics.domain.models import UserStats, TaskActivity


def _get_conn():
    path = os.environ.get("DB_PATH", "tasks.db")
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_analytics_db():
    conn = _get_conn()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS analytics_activity (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id     INTEGER NOT NULL,
                user_id     INTEGER NOT NULL,
                title       TEXT    NOT NULL DEFAULT '',
                action      TEXT    NOT NULL,
                occurred_at TEXT    NOT NULL
            );
            CREATE TABLE IF NOT EXISTS analytics_user_stats (
                user_id          INTEGER PRIMARY KEY,
                total_tasks      INTEGER NOT NULL DEFAULT 0,
                completed_tasks  INTEGER NOT NULL DEFAULT 0,
                deleted_tasks    INTEGER NOT NULL DEFAULT 0,
                last_activity_at TEXT
            );
        """)
        conn.commit()
    finally:
        conn.close()


class AnalyticsRepository:

    def record_activity(self, activity: TaskActivity) -> None:
        conn = _get_conn()
        try:
            conn.execute(
                "INSERT INTO analytics_activity (task_id, user_id, title, action, occurred_at) VALUES (?,?,?,?,?)",
                (activity.task_id, activity.user_id, activity.title,
                 activity.action, activity.occurred_at.isoformat())
            )
            # Оновлюємо агреговану статистику
            conn.execute("""
                INSERT INTO analytics_user_stats (user_id, total_tasks, completed_tasks, deleted_tasks, last_activity_at)
                VALUES (?, 0, 0, 0, NULL)
                ON CONFLICT(user_id) DO NOTHING
            """, (activity.user_id,))

            if activity.action == "created":
                conn.execute("""
                    UPDATE analytics_user_stats
                    SET total_tasks = total_tasks + 1, last_activity_at = ?
                    WHERE user_id = ?
                """, (activity.occurred_at.isoformat(), activity.user_id))
            elif activity.action == "completed":
                conn.execute("""
                    UPDATE analytics_user_stats
                    SET completed_tasks = completed_tasks + 1, last_activity_at = ?
                    WHERE user_id = ?
                """, (activity.occurred_at.isoformat(), activity.user_id))
            elif activity.action == "deleted":
                conn.execute("""
                    UPDATE analytics_user_stats
                    SET deleted_tasks = deleted_tasks + 1, last_activity_at = ?
                    WHERE user_id = ?
                """, (activity.occurred_at.isoformat(), activity.user_id))

            conn.commit()
        finally:
            conn.close()

    def get_user_stats(self, user_id: int) -> Optional[UserStats]:
        conn = _get_conn()
        try:
            row = conn.execute(
                "SELECT * FROM analytics_user_stats WHERE user_id=?", (user_id,)
            ).fetchone()
            if not row:
                return None
            return UserStats(
                user_id=row["user_id"],
                total_tasks=row["total_tasks"],
                completed_tasks=row["completed_tasks"],
                deleted_tasks=row["deleted_tasks"],
                last_activity_at=datetime.fromisoformat(row["last_activity_at"])
                    if row["last_activity_at"] else None,
            )
        finally:
            conn.close()

    def get_recent_activity(self, user_id: int, limit: int = 10) -> List[TaskActivity]:
        conn = _get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM analytics_activity WHERE user_id=? ORDER BY occurred_at DESC LIMIT ?",
                (user_id, limit)
            ).fetchall()
            return [TaskActivity(
                task_id=r["task_id"], user_id=r["user_id"],
                title=r["title"], action=r["action"],
                occurred_at=datetime.fromisoformat(r["occurred_at"]),
            ) for r in rows]
        finally:
            conn.close()
