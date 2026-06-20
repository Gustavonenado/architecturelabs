"""
audit/audit_log.py — компонент аудит-логу.
Окремий модуль з власною відповідальністю: записує хто, коли і що зробив.
Має чіткий інтерфейс — основний Handler знає тільки про інтерфейс (DIP).
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
import sqlite3
import os


# ── Контракт (інтерфейс) ─────────────────────────────────────────────────────

@dataclass(frozen=True)
class AuditEntry:
    """Незмінний запис аудиту."""
    user_id: int
    action: str      # "task.created", "task.completed" тощо
    entity_id: int
    details: str
    occurred_at: datetime = None

    def __post_init__(self):
        object.__setattr__(self, 'occurred_at', self.occurred_at or datetime.utcnow())


class IAuditLog(ABC):
    @abstractmethod
    def record(self, entry: AuditEntry) -> None:
        pass


# ── Реалізація: запис у SQLite ────────────────────────────────────────────────

class SqliteAuditLog(IAuditLog):
    """Записує аудит у таблицю audit_log в SQLite."""

    def __init__(self, db_path: str = None):
        self._db_path = db_path  # None = читати з env динамічно

    def record(self, entry: AuditEntry) -> None:
        path = self._db_path or os.environ.get("DB_PATH", "tasks.db")
        conn = sqlite3.connect(path)
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS audit_log (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id    INTEGER NOT NULL,
                    action     TEXT    NOT NULL,
                    entity_id  INTEGER NOT NULL,
                    details    TEXT    NOT NULL,
                    occurred_at TEXT   NOT NULL
                )
            """)
            conn.execute(
                "INSERT INTO audit_log (user_id, action, entity_id, details, occurred_at) VALUES (?,?,?,?,?)",
                (entry.user_id, entry.action, entry.entity_id,
                 entry.details, entry.occurred_at.isoformat())
            )
            conn.commit()
        finally:
            conn.close()


# ── Реалізація: логування в пам'ять (для тестів) ─────────────────────────────

class InMemoryAuditLog(IAuditLog):
    def __init__(self):
        self.entries = []

    def record(self, entry: AuditEntry) -> None:
        self.entries.append(entry)


# ── Реалізація: падає (для тестів поведінки при збої) ────────────────────────

class FailingAuditLog(IAuditLog):
    def record(self, entry: AuditEntry) -> None:
        raise RuntimeError("Аудит-сервіс недоступний")
