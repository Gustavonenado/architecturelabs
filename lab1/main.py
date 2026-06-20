"""
main.py — Flask REST API для Task Manager.
"""
from flask import Flask, request, jsonify, g
from functools import wraps
from datetime import datetime

from database import init_db, db
from models import TaskData, validate_email, validate_password, validate_status_transition
from auth import hash_password, verify_password, create_token, decode_token

app = Flask(__name__)


def init_app():
    init_db()


# ── Helpers ───────────────────────────────────────────────────────────────────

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


def row_to_dict(row):
    return dict(row)


def get_task_or_404(task_id, user_id, conn):
    row = conn.execute(
        "SELECT * FROM tasks WHERE id=? AND user_id=?", (task_id, user_id)
    ).fetchone()
    if not row:
        return None
    return row


# ── Auth endpoints ────────────────────────────────────────────────────────────

@app.post("/auth/register")
def register():
    body = request.get_json(silent=True) or {}
    try:
        email = validate_email(body.get("email", ""))
        password = validate_password(body.get("password", ""))
    except ValueError as e:
        return jsonify({"detail": str(e)}), 400

    with db() as conn:
        if conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
            return jsonify({"detail": "Користувач з таким email вже існує"}), 409
        conn.execute(
            "INSERT INTO users (email, password) VALUES (?, ?)",
            (email, hash_password(password))
        )
        user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        return jsonify({"id": user["id"], "email": user["email"], "created_at": user["created_at"]}), 201


@app.post("/auth/login")
def login():
    body = request.get_json(silent=True) or {}
    with db() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE email=?", (body.get("email", "").strip().lower(),)
        ).fetchone()
        if not user or not verify_password(body.get("password", ""), user["password"]):
            return jsonify({"detail": "Невірний email або пароль"}), 401
        token = create_token(user["id"])
        return jsonify({"access_token": token, "token_type": "bearer"})


# ── Task endpoints ────────────────────────────────────────────────────────────

@app.get("/tasks")
@login_required
def list_tasks():
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM tasks WHERE user_id=? ORDER BY created_at DESC", (g.user_id,)
        ).fetchall()
        return jsonify([row_to_dict(r) for r in rows])


@app.post("/tasks")
@login_required
def create_task():
    body = request.get_json(silent=True) or {}
    deadline = None
    if body.get("deadline"):
        try:
            deadline = datetime.fromisoformat(body["deadline"].replace("Z", ""))
        except ValueError:
            return jsonify({"detail": "Невалідний формат дедлайну"}), 400

    try:
        task = TaskData(
            title=body.get("title", ""),
            deadline=deadline,
            description=body.get("description", "")
        )
    except ValueError as e:
        return jsonify({"detail": str(e)}), 400

    with db() as conn:
        conn.execute(
            "INSERT INTO tasks (user_id, title, description, deadline) VALUES (?,?,?,?)",
            (g.user_id, task.title, task.description,
             task.deadline.isoformat() if task.deadline else None)
        )
        row = conn.execute("SELECT * FROM tasks WHERE id=last_insert_rowid()").fetchone()
        return jsonify(row_to_dict(row)), 201


@app.get("/tasks/<int:task_id>")
@login_required
def get_task(task_id):
    with db() as conn:
        row = get_task_or_404(task_id, g.user_id, conn)
        if not row:
            return jsonify({"detail": "Завдання не знайдено"}), 404
        return jsonify(row_to_dict(row))


@app.put("/tasks/<int:task_id>")
@login_required
def update_task(task_id):
    body = request.get_json(silent=True) or {}
    deadline = None
    if body.get("deadline"):
        try:
            deadline = datetime.fromisoformat(body["deadline"].replace("Z", ""))
        except ValueError:
            return jsonify({"detail": "Невалідний формат дедлайну"}), 400

    try:
        task = TaskData(
            title=body.get("title", ""),
            deadline=deadline,
            description=body.get("description", "")
        )
    except ValueError as e:
        return jsonify({"detail": str(e)}), 400

    with db() as conn:
        if not get_task_or_404(task_id, g.user_id, conn):
            return jsonify({"detail": "Завдання не знайдено"}), 404
        conn.execute(
            "UPDATE tasks SET title=?, description=?, deadline=?, updated_at=datetime('now') WHERE id=? AND user_id=?",
            (task.title, task.description,
             task.deadline.isoformat() if task.deadline else None,
             task_id, g.user_id)
        )
        return jsonify(row_to_dict(conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()))


@app.delete("/tasks/<int:task_id>")
@login_required
def delete_task(task_id):
    with db() as conn:
        if not get_task_or_404(task_id, g.user_id, conn):
            return jsonify({"detail": "Завдання не знайдено"}), 404
        conn.execute("DELETE FROM tasks WHERE id=? AND user_id=?", (task_id, g.user_id))
        return "", 204


@app.patch("/tasks/<int:task_id>/complete")
@login_required
def complete_task(task_id):
    with db() as conn:
        row = get_task_or_404(task_id, g.user_id, conn)
        if not row:
            return jsonify({"detail": "Завдання не знайдено"}), 404
        try:
            validate_status_transition(row["status"], "done")
        except ValueError as e:
            return jsonify({"detail": str(e)}), 409
        conn.execute(
            "UPDATE tasks SET status='done', updated_at=datetime('now') WHERE id=?", (task_id,)
        )
        return jsonify(row_to_dict(conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()))


if __name__ == "__main__":
    init_app()
    app.run(debug=True)
