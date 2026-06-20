"""
presentation/main.py — Flask контролери. Знає тільки про HTTP і Application layer.
Маппить доменні помилки → HTTP статуси.
"""
from flask import Flask, request, jsonify, g
from functools import wraps
from datetime import datetime

from dto import (
    RegisterDTO, LoginDTO, CreateTaskDTO, UpdateTaskDTO
)
from use_cases import (
    RegisterUseCase, LoginUseCase,
    ListTasksUseCase, GetTaskUseCase, CreateTaskUseCase,
    UpdateTaskUseCase, DeleteTaskUseCase, CompleteTaskUseCase
)
from errors import DomainError, ValidationError, NotFoundError, ConflictError
from database import init_db
from sqlite_repositories import SqliteUserRepository, SqliteTaskRepository
from auth import hash_password, verify_password, create_token, decode_token

app = Flask(__name__)


# ── Dependency wiring ─────────────────────────────────────────────────────────

def make_user_repo():
    return SqliteUserRepository()


def make_task_repo():
    return SqliteTaskRepository()


# ── Error mapping: DomainError → HTTP ────────────────────────────────────────

def handle_domain_error(e: DomainError):
    if isinstance(e, NotFoundError):
        return jsonify({"detail": str(e)}), 404
    if isinstance(e, ConflictError):
        return jsonify({"detail": str(e)}), 409
    if isinstance(e, ValidationError):
        return jsonify({"detail": str(e)}), 400
    return jsonify({"detail": str(e)}), 400


# ── Auth middleware ───────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return jsonify({"detail": "Потрібна авторизація"}), 401
        token = auth.removeprefix("Bearer ").strip()
        try:
            payload = decode_token(token)
        except ValueError as e:
            return jsonify({"detail": str(e)}), 401
        g.user_id = payload["sub"]
        return f(*args, **kwargs)
    return wrapper


def parse_deadline():
    body = request.get_json(silent=True) or {}
    deadline = None
    if body.get("deadline"):
        try:
            deadline = datetime.fromisoformat(body["deadline"].replace("Z", ""))
        except ValueError:
            return None, jsonify({"detail": "Невалідний формат дедлайну"}), 400
    return deadline, None, None


# ── Auth endpoints ────────────────────────────────────────────────────────────

@app.post("/auth/register")
def register():
    body = request.get_json(silent=True) or {}
    dto = RegisterDTO(email=body.get("email", ""), password=body.get("password", ""))
    try:
        result = RegisterUseCase(make_user_repo(), hash_password).execute(dto)
        return jsonify({"id": result.id, "email": result.email,
                        "created_at": result.created_at}), 201
    except DomainError as e:
        return handle_domain_error(e)


@app.post("/auth/login")
def login():
    body = request.get_json(silent=True) or {}
    dto = LoginDTO(email=body.get("email", ""), password=body.get("password", ""))
    try:
        result = LoginUseCase(make_user_repo(), verify_password, create_token).execute(dto)
        return jsonify({"access_token": result.access_token, "token_type": result.token_type})
    except DomainError as e:
        return handle_domain_error(e)


# ── Task endpoints ────────────────────────────────────────────────────────────

@app.get("/tasks")
@login_required
def list_tasks():
    result = ListTasksUseCase(make_task_repo()).execute(g.user_id)
    return jsonify([vars(t) for t in result])


@app.post("/tasks")
@login_required
def create_task():
    body = request.get_json(silent=True) or {}
    deadline, err, code = parse_deadline()
    if err:
        return err, code

    dto = CreateTaskDTO(
        user_id=g.user_id,
        title=body.get("title", ""),
        description=body.get("description", ""),
        deadline=deadline,
    )
    try:
        result = CreateTaskUseCase(make_task_repo()).execute(dto)
        return jsonify(vars(result)), 201
    except DomainError as e:
        return handle_domain_error(e)


@app.get("/tasks/<int:task_id>")
@login_required
def get_task(task_id):
    try:
        result = GetTaskUseCase(make_task_repo()).execute(task_id, g.user_id)
        return jsonify(vars(result))
    except DomainError as e:
        return handle_domain_error(e)


@app.put("/tasks/<int:task_id>")
@login_required
def update_task(task_id):
    body = request.get_json(silent=True) or {}
    deadline, err, code = parse_deadline()
    if err:
        return err, code

    dto = UpdateTaskDTO(
        task_id=task_id,
        user_id=g.user_id,
        title=body.get("title", ""),
        description=body.get("description", ""),
        deadline=deadline,
    )
    try:
        result = UpdateTaskUseCase(make_task_repo()).execute(dto)
        return jsonify(vars(result))
    except DomainError as e:
        return handle_domain_error(e)


@app.delete("/tasks/<int:task_id>")
@login_required
def delete_task(task_id):
    try:
        DeleteTaskUseCase(make_task_repo()).execute(task_id, g.user_id)
        return "", 204
    except DomainError as e:
        return handle_domain_error(e)


@app.patch("/tasks/<int:task_id>/complete")
@login_required
def complete_task(task_id):
    try:
        result = CompleteTaskUseCase(make_task_repo()).execute(task_id, g.user_id)
        return jsonify(vars(result))
    except DomainError as e:
        return handle_domain_error(e)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
