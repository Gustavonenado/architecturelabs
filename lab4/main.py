"""
presentation/main.py — тонкі контролери.
Режим комунікації визначається змінною середовища COMM_MODE=sync|async (default: async).
"""
import os
from flask import Flask, request, jsonify, g
from functools import wraps
from datetime import datetime

from errors import DomainError, ValidationError, NotFoundError, ConflictError
from database import init_db, db
from sqlite_repositories import SqliteUserRepository, SqliteTaskRepository
from auth import hash_password, verify_password, create_token, decode_token

from cmd_commands import (
    RegisterUserCommand, LoginUserCommand,
    CreateTaskCommand, UpdateTaskCommand,
    DeleteTaskCommand, CompleteTaskCommand,
)
from cmd_handlers import (
    RegisterUserHandler, LoginUserHandler,
    CreateTaskHandlerSync, CompleteTaskHandlerSync,
    CreateTaskHandlerAsync, CompleteTaskHandlerAsync,
    UpdateTaskHandler, DeleteTaskHandler,
    AuditEventSubscriber,
)
from qry_queries import GetTaskQuery, ListTasksQuery
from qry_handlers import GetTaskHandler, ListTasksHandler

from audit_log import SqliteAuditLog
from domain_events import TaskCreated, TaskCompleted
from event_bus import event_bus

app = Flask(__name__)
COMM_MODE = os.environ.get("COMM_MODE", "async")

# ── Налаштування підписників (асинхронний режим) ──────────────────────────────

_subscribers_registered = False

def setup_subscribers():
    global _subscribers_registered
    if _subscribers_registered:
        return
    audit = SqliteAuditLog()
    subscriber = AuditEventSubscriber(audit)
    event_bus.subscribe(TaskCreated, subscriber.on_task_created)
    event_bus.subscribe(TaskCompleted, subscriber.on_task_completed)
    _subscribers_registered = True


# ── Factories ─────────────────────────────────────────────────────────────────

def user_repo(): return SqliteUserRepository()
def task_repo(): return SqliteTaskRepository()
def audit_log(): return SqliteAuditLog()


def make_create_handler():
    if COMM_MODE == "sync":
        return CreateTaskHandlerSync(task_repo(), audit_log())
    return CreateTaskHandlerAsync(task_repo(), event_bus)


def make_complete_handler():
    if COMM_MODE == "sync":
        return CompleteTaskHandlerSync(task_repo(), audit_log())
    return CompleteTaskHandlerAsync(task_repo(), event_bus)


# ── Error mapping ─────────────────────────────────────────────────────────────

def handle_error(e: DomainError):
    if isinstance(e, NotFoundError):
        return jsonify({"detail": str(e)}), 404
    if isinstance(e, ConflictError):
        return jsonify({"detail": str(e)}), 409
    return jsonify({"detail": str(e)}), 400


# ── Auth middleware ───────────────────────────────────────────────────────────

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
    cmd = RegisterUserCommand(email=body.get("email", ""), password=body.get("password", ""))
    try:
        user_id = RegisterUserHandler(user_repo(), hash_password).handle(cmd)
        with db() as conn:
            row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        return jsonify({"id": row["id"], "email": row["email"],
                        "created_at": row["created_at"]}), 201
    except DomainError as e:
        return handle_error(e)


@app.post("/auth/login")
def login():
    body = request.get_json(silent=True) or {}
    cmd = LoginUserCommand(email=body.get("email", ""), password=body.get("password", ""))
    try:
        token = LoginUserHandler(user_repo(), verify_password, create_token).handle(cmd)
        return jsonify({"access_token": token, "token_type": "bearer"})
    except DomainError as e:
        return handle_error(e)


# ── Tasks — команди ───────────────────────────────────────────────────────────

@app.post("/tasks")
@login_required
def create_task():
    body = request.get_json(silent=True) or {}
    deadline, err = _parse_deadline()
    if err:
        return err
    cmd = CreateTaskCommand(user_id=g.user_id, title=body.get("title", ""),
                            description=body.get("description", ""), deadline=deadline)
    try:
        task_id = make_create_handler().handle(cmd)
        rm = GetTaskHandler(db).handle(GetTaskQuery(task_id, g.user_id))
        return jsonify(vars(rm)), 201
    except DomainError as e:
        return handle_error(e)


@app.put("/tasks/<int:task_id>")
@login_required
def update_task(task_id):
    body = request.get_json(silent=True) or {}
    deadline, err = _parse_deadline()
    if err:
        return err
    cmd = UpdateTaskCommand(task_id=task_id, user_id=g.user_id,
                            title=body.get("title", ""),
                            description=body.get("description", ""), deadline=deadline)
    try:
        UpdateTaskHandler(task_repo()).handle(cmd)
        rm = GetTaskHandler(db).handle(GetTaskQuery(task_id, g.user_id))
        return jsonify(vars(rm))
    except DomainError as e:
        return handle_error(e)


@app.delete("/tasks/<int:task_id>")
@login_required
def delete_task(task_id):
    cmd = DeleteTaskCommand(task_id=task_id, user_id=g.user_id)
    try:
        DeleteTaskHandler(task_repo()).handle(cmd)
        return "", 204
    except DomainError as e:
        return handle_error(e)


@app.patch("/tasks/<int:task_id>/complete")
@login_required
def complete_task(task_id):
    cmd = CompleteTaskCommand(task_id=task_id, user_id=g.user_id)
    try:
        make_complete_handler().handle(cmd)
        rm = GetTaskHandler(db).handle(GetTaskQuery(task_id, g.user_id))
        return jsonify(vars(rm))
    except DomainError as e:
        return handle_error(e)


# ── Tasks — запити ────────────────────────────────────────────────────────────

@app.get("/tasks")
@login_required
def list_tasks():
    status = request.args.get("status")
    result = ListTasksHandler(db).handle(ListTasksQuery(user_id=g.user_id, status=status))
    return jsonify([vars(r) for r in result])


@app.get("/tasks/<int:task_id>")
@login_required
def get_task(task_id):
    try:
        rm = GetTaskHandler(db).handle(GetTaskQuery(task_id=task_id, user_id=g.user_id))
        return jsonify(vars(rm))
    except DomainError as e:
        return handle_error(e)


if __name__ == "__main__":
    init_db()
    setup_subscribers()
    print(f"[main] Режим комунікації: {COMM_MODE}")
    app.run(debug=True)
