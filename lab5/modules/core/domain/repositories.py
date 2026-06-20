"""
domain/repositories.py — інтерфейси репозиторіїв (порти).
Домен визначає контракт, інфраструктура реалізує.
"""
from abc import ABC, abstractmethod
from typing import Optional, List

from modules.core.domain.entities import User, Task


class IUserRepository(ABC):

    @abstractmethod
    def find_by_email(self, email: str) -> Optional[User]:
        pass

    @abstractmethod
    def save(self, user: User) -> User:
        pass


class ITaskRepository(ABC):

    @abstractmethod
    def find_by_id(self, task_id: int, user_id: int) -> Optional[Task]:
        pass

    @abstractmethod
    def find_all_by_user(self, user_id: int) -> List[Task]:
        pass

    @abstractmethod
    def save(self, task: Task) -> Task:
        pass

    @abstractmethod
    def update(self, task: Task) -> Task:
        pass

    @abstractmethod
    def delete(self, task_id: int, user_id: int) -> None:
        pass
