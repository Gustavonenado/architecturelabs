"""
application/dto.py — Data Transfer Objects.
Прості структури для передачі даних між шарами.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class RegisterDTO:
    email: str
    password: str


@dataclass
class LoginDTO:
    email: str
    password: str


@dataclass
class CreateTaskDTO:
    user_id: int
    title: str
    description: str = ""
    deadline: Optional[datetime] = None


@dataclass
class UpdateTaskDTO:
    task_id: int
    user_id: int
    title: str
    description: str = ""
    deadline: Optional[datetime] = None


@dataclass
class TaskResponseDTO:
    id: int
    user_id: int
    title: str
    description: str
    status: str
    deadline: Optional[str]
    created_at: str
    updated_at: str


@dataclass
class UserResponseDTO:
    id: int
    email: str
    created_at: str


@dataclass
class TokenDTO:
    access_token: str
    token_type: str = "bearer"
