"""
domain/factory.py — Domain Factory.
Створює доменні об'єкти з перевіркою інваріантів.
Прості інваріанти — перевіряє сама.
Складні (унікальність email) — приймає репозиторій через DIP.
"""
from datetime import datetime
from typing import Optional

from modules.core.domain.entities import User, Task, TaskStatus
from modules.core.domain.value_objects import Email, TaskTitle, Deadline
from modules.core.domain.repositories import IUserRepository
from modules.core.domain.errors import ValidationError, ConflictError


class UserFactory:

    @staticmethod
    def create(email: str, password_hash: str,
               user_repo: IUserRepository) -> User:
        """
        Створює нового користувача.
        Перевіряє: валідність email (просто),
                   унікальність email (через репозиторій).
        """
        email_vo = Email(email)  # кидає ValidationError якщо невалідний

        existing = user_repo.find_by_email(email_vo.value)
        if existing:
            raise ConflictError("Користувач з таким email вже існує")

        return User(id=None, email=email_vo, password_hash=password_hash)


class TaskFactory:

    @staticmethod
    def create(user_id: int, title: str, description: str,
               deadline: Optional[datetime]) -> Task:
        """
        Створює нове завдання.
        Перевіряє: назва не порожня, дедлайн не в минулому.
        """
        title_vo = TaskTitle(title)
        deadline_vo = Deadline(deadline) if deadline else None

        return Task(
            id=None,
            user_id=user_id,
            title=title_vo,
            description=description,
            status=TaskStatus.TODO,
            deadline=deadline_vo,
        )

    @staticmethod
    def update(task: Task, title: str, description: str,
               deadline: Optional[datetime]) -> Task:
        """Оновлює існуюче завдання через метод самої entity."""
        title_vo = TaskTitle(title)
        deadline_vo = Deadline(deadline) if deadline else None
        task.update(title_vo, description, deadline_vo)
        return task
