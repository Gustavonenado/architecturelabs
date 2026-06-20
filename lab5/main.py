"""
presentation/main.py — тонкі контролери.
Використовують тільки публічні API модулів.
"""
from flask import Flask, request, jsonify, g
from functools import wraps
from datetime import datetime

from modules.core.application.service import CoreService
from modules.core.domain.errors import DomainError, NotFoundError, ConflictError, ValidationError
from modules.core.public_api import (
    RegisterRequest, LoginRequest,
    CreateTaskRequest, UpdateTaskRequest,
)
from modules.core.infrastructure.auth import decode_token
from modules.core.infrastructure.database import init_db

from modules.analytics.application.service import AnalyticsService, setup_analytics_subscribers

app = Flask(__name__)
_core = CoreService()
_analytics = AnalyticsService()


def handle_error(e: DomainError):
    if isinstance(e, NotFoundError):
        return jsonify({"detail": str(e)}), 404
    if isinstance(e, ConflictError):
        return jsonify({"detail": str(e)}), 409
    return jsonify({"detail": str(e)}), 400


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return jsonify({"detail": "Потрібна авторизація"}), 401
        try:
            payload = decode_token(auth.removeprefix("Bearer ").strip())
        except ValueError as e:
            return jsonify({"detail": str(e)}), 401
        g.user_id = payload["sub"]
        return f(*args, **kwargs)
    return wrapper


def _parse_deadline():
    body = request.get_json(silent=True) or {}
    if not body.get("deadline"):
        return None, None
    try:
        return datetime.fromisoformat(body["deadline"].replace("Z", "")), None
    except ValueError:
        return None, (jsonify({"detail": "Невалідний формат дедлайну"}), 400)


# ── Auth ──────────────────────────────────────────────────────────────────────

@app.post("/auth/register")
def register():
    body = request.get_json(silent=True) or {}
    try:
        result = _core.register(RegisterRequest(
            email=body.get("email", ""),
            password=body.get("password", ""),
        ))
        return jsonify(vars(result)), 201
    except DomainError as e:
        return handle_error(e)


@app.post("/auth/login")
def login():
    body = request.get_json(silent=True) or {}
    try:
        result = _core.login(LoginRequest(
            email=body.get("email", ""),
            password=body.get("password", ""),
        ))
        return jsonify(vars(result))
    except DomainError as e:
        return handle_error(e)


# ── Tasks ─────────────────────────────────────────────────────────────────────

@app.get("/tasks")
@login_required
def list_tasks():
    status = request.args.get("status")
    result = _core.list_tasks(g.user_id, status)
    return jsonify([vars(t) for t in result])


@app.post("/tasks")
@login_required
def create_task():
    body = request.get_json(silent=True) or {}
    deadline, err = _parse_deadline()
    if err:
        return err
    try:
        result = _core.create_task(CreateTaskRequest(
            user_id=g.user_id,
            title=body.get("title", ""),
            description=body.get("description", ""),
            deadline=deadline,
        ))
        return jsonify(vars(result)), 201
    except DomainError as e:
        return handle_error(e)


@app.get("/tasks/<int:task_id>")
@login_required
def get_task(task_id):
    try:
        result = _core.get_task(task_id, g.user_id)
        return jsonify(vars(result))
    except DomainError as e:
        return handle_error(e)


@app.put("/tasks/<int:task_id>")
@login_required
def update_task(task_id):
    body = request.get_json(silent=True) or {}
    deadline, err = _parse_deadline()
    if err:
        return err
    try:
        result = _core.update_task(UpdateTaskRequest(
            task_id=task_id,
            user_id=g.user_id,
            title=body.get("title", ""),
            description=body.get("description", ""),
            deadline=deadline,
        ))
        return jsonify(vars(result))
    except DomainError as e:
        return handle_error(e)


@app.delete("/tasks/<int:task_id>")
@login_required
def delete_task(task_id):
    try:
        _core.delete_task(task_id, g.user_id)
        return "", 204
    except DomainError as e:
        return handle_error(e)


@app.patch("/tasks/<int:task_id>/complete")
@login_required
def complete_task(task_id):
    try:
        result = _core.complete_task(task_id, g.user_id)
        return jsonify(vars(result))
    except DomainError as e:
        return handle_error(e)


# ── Analytics endpoints ───────────────────────────────────────────────────────

@app.get("/analytics/stats")
@login_required
def user_stats():
    result = _analytics.get_user_stats(g.user_id)
    return jsonify(vars(result))


@app.get("/analytics/activity")
@login_required
def user_activity():
    result = _analytics.get_recent_activity(g.user_id)
    return jsonify([vars(a) for a in result])


if __name__ == "__main__":
    init_db()
    setup_analytics_subscribers()
    app.run(debug=True)
