"""
infrastructure/mapper.py — маппер між рядками БД і доменними об'єктами.
Живе в Infrastructure, бо знає і про БД, і про домен.
"""
from datetime import datetime
from typing import Optional

from modules.core.domain.entities import User, Task
from modules.core.domain.value_objects import Email, TaskTitle, Deadline


def row_to_user(row) -> User:
    return User(
        id=row["id"],
        email=Email(row["email"]),
        password_hash=row["password"],
        created_at=_parse_dt(row["created_at"]),
    )


def row_to_task(row) -> Task:
    deadline = None
    if row["deadline"]:
        deadline = Deadline(datetime.fromisoformat(row["deadline"]))

    return Task(
        id=row["id"],
        user_id=row["user_id"],
        title=TaskTitle(row["title"]),
        description=row["description"],
        status=row["status"],
        deadline=deadline,
        created_at=_parse_dt(row["created_at"]),
        updated_at=_parse_dt(row["updated_at"]),
    )


def _parse_dt(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None
