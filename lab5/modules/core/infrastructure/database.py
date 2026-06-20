"""
infrastructure/database.py — SQLite підключення та ініціалізація.
"""
import sqlite3
import os
from contextlib import contextmanager

DB_PATH = os.environ.get("DB_PATH", "tasks.db")


def get_connection():
    conn = sqlite3.connect(os.environ.get("DB_PATH", DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


@contextmanager
def db():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                email      TEXT    NOT NULL UNIQUE,
                password   TEXT    NOT NULL,
                created_at TEXT    NOT NULL DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS tasks (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL REFERENCES users(id),
                title       TEXT    NOT NULL,
                description TEXT    NOT NULL DEFAULT '',
                status      TEXT    NOT NULL DEFAULT 'todo',
                deadline    TEXT,
                created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
                updated_at  TEXT    NOT NULL DEFAULT (datetime('now'))
            );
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
