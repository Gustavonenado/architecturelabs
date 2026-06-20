"""
modules/analytics/public_api.py — публічний контракт Analytics модуля.
modules/analytics/application/service.py — сервіс аналітики + підписник на події.
"""
from dataclasses import dataclass
from typing import Optional, List
from datetime import datetime


# ── Публічні DTO Analytics ────────────────────────────────────────────────────

@dataclass
class UserStatsDTO:
    user_id: int
    total_tasks: int
    completed_tasks: int
    deleted_tasks: int
    completion_rate: float
    last_activity_at: Optional[str]


@dataclass
class ActivityDTO:
    task_id: int
    action: str
    title: str
    occurred_at: str
