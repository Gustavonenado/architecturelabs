"""
modules/core/public_api.py — публічний контракт Core модуля.
Інші модулі імпортують ТІЛЬКИ звідси. Внутрішні класи закриті.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List


# ── Публічні DTO (те що Core показує назовні) ─────────────────────────────────

@dataclass
class TaskDTO:
    id: int
    user_id: int
    title: str
    status: str
    created_at: str
    updated_at: str


@dataclass
class UserDTO:
    id: int
    email: str
    created_at: str


@dataclass
class CreateTaskRequest:
    user_id: int
    title: str
    description: str = ""
    deadline: Optional[datetime] = None


@dataclass
class UpdateTaskRequest:
    task_id: int
    user_id: int
    title: str
    description: str = ""
    deadline: Optional[datetime] = None


@dataclass
class RegisterRequest:
    email: str
    password: str


@dataclass
class LoginRequest:
    email: str
    password: str


@dataclass
class TokenDTO:
    access_token: str
    token_type: str = "bearer"
