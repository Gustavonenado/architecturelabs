"""
auth.py — JWT-токени та хешування паролів.
"""
import os
import hashlib
import hmac
import base64
import json
import time

SECRET = os.environ.get("SECRET_KEY", "dev-secret-change-in-prod")


# --- Password hashing (PBKDF2, без зовнішніх залежностей) ---

def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
    return base64.b64encode(salt + dk).decode()


def verify_password(password: str, stored: str) -> bool:
    raw = base64.b64decode(stored.encode())
    salt, dk = raw[:16], raw[16:]
    check = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
    return hmac.compare_digest(dk, check)


# --- JWT (мінімальний HS256, без зовнішніх бібліотек) ---

def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64url_decode(s: str) -> bytes:
    pad = 4 - len(s) % 4
    return base64.urlsafe_b64decode(s + "=" * pad)


def create_token(user_id: int, expires_in: int = 3600) -> str:
    header = _b64url(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = _b64url(json.dumps({
        "sub": user_id,
        "exp": int(time.time()) + expires_in
    }).encode())
    sig_input = f"{header}.{payload}".encode()
    sig = hmac.new(SECRET.encode(), sig_input, hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64url(sig)}"


def decode_token(token: str) -> dict:
    try:
        header, payload, sig = token.split(".")
    except ValueError:
        raise ValueError("Невалідний токен")

    sig_input = f"{header}.{payload}".encode()
    expected = hmac.new(SECRET.encode(), sig_input, hashlib.sha256).digest()
    if not hmac.compare_digest(expected, _b64url_decode(sig)):
        raise ValueError("Підпис токена невірний")

    data = json.loads(_b64url_decode(payload))
    if data.get("exp", 0) < time.time():
        raise ValueError("Токен прострочений")

    return data
