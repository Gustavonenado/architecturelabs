"""
test_unit.py — юніт-тести бізнес-логіки (без БД, без Flask).
Запуск: python -m unittest tests/test_unit.py -v
"""
import unittest
from datetime import datetime, timedelta
from models import (
    validate_email, validate_password, validate_title,
    validate_deadline, validate_status_transition, TaskData
)
from auth import hash_password, verify_password, create_token, decode_token


class TestValidateEmail(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_email("User@Example.COM"), "user@example.com")

    def test_no_at(self):
        with self.assertRaises(ValueError):
            validate_email("notanemail")

    def test_no_domain(self):
        with self.assertRaises(ValueError):
            validate_email("user@")

    def test_spaces_stripped(self):
        self.assertEqual(validate_email("  a@b.com  "), "a@b.com")


class TestValidatePassword(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(validate_password("secret"), "secret")

    def test_too_short(self):
        with self.assertRaisesRegex(ValueError, "6 символів"):
            validate_password("abc")

    def test_exactly_6(self):
        self.assertEqual(validate_password("123456"), "123456")


class TestValidateTitle(unittest.TestCase):
    def test_strips_spaces(self):
        self.assertEqual(validate_title("  Зробити щось  "), "Зробити щось")

    def test_empty(self):
        with self.assertRaisesRegex(ValueError, "порожньою"):
            validate_title("   ")

    def test_too_long(self):
        with self.assertRaises(ValueError):
            validate_title("x" * 201)


class TestValidateDeadline(unittest.TestCase):
    def test_none_ok(self):
        self.assertIsNone(validate_deadline(None))

    def test_future_ok(self):
        future = datetime.utcnow() + timedelta(days=1)
        self.assertEqual(validate_deadline(future), future)

    def test_past_fails(self):
        past = datetime.utcnow() - timedelta(seconds=1)
        with self.assertRaisesRegex(ValueError, "минулому"):
            validate_deadline(past)


class TestStatusTransition(unittest.TestCase):
    def test_todo_to_done_ok(self):
        validate_status_transition("todo", "done")  # не кидає

    def test_done_to_done_fails(self):
        with self.assertRaisesRegex(ValueError, "вже done"):
            validate_status_transition("done", "done")

    def test_unknown_status(self):
        with self.assertRaisesRegex(ValueError, "Невідомий"):
            validate_status_transition("todo", "in_progress")


class TestTaskData(unittest.TestCase):
    def test_valid(self):
        t = TaskData(title="  Купити молоко  ")
        self.assertEqual(t.title, "Купити молоко")
        self.assertIsNone(t.deadline)

    def test_invalid_title(self):
        with self.assertRaises(ValueError):
            TaskData(title="")

    def test_past_deadline(self):
        with self.assertRaises(ValueError):
            TaskData(title="Test", deadline=datetime(2000, 1, 1))


class TestPasswordHashing(unittest.TestCase):
    def test_hash_and_verify(self):
        h = hash_password("mypassword")
        self.assertTrue(verify_password("mypassword", h))

    def test_wrong_password(self):
        h = hash_password("mypassword")
        self.assertFalse(verify_password("wrong", h))

    def test_different_hashes(self):
        # Різна сіль → різний хеш
        self.assertNotEqual(hash_password("same"), hash_password("same"))


class TestJWT(unittest.TestCase):
    def test_roundtrip(self):
        token = create_token(42)
        payload = decode_token(token)
        self.assertEqual(payload["sub"], 42)

    def test_tampered_fails(self):
        token = create_token(1)
        parts = token.split(".")
        parts[1] = parts[1][:-1] + ("A" if parts[1][-1] != "A" else "B")
        with self.assertRaises(ValueError):
            decode_token(".".join(parts))

    def test_invalid_format(self):
        with self.assertRaises(ValueError):
            decode_token("not.valid")


if __name__ == "__main__":
    unittest.main()
