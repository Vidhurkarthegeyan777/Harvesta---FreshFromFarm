"""Accounts: password hashing, registration and login."""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets

from . import db

ITERATIONS = 200_000
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?\d{10,13}$")


class AuthError(ValueError):
    pass


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS).hex()
    return f"pbkdf2${ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iters, salt, digest = stored.split("$")
    except ValueError:
        return False
    check = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iters)).hex()
    return hmac.compare_digest(check, digest)


def register(name: str, email: str, phone: str, password: str, role: str,
             location: str = "", farm_name: str = "") -> int:
    name, email, phone = name.strip(), email.strip().lower(), phone.strip().replace(" ", "")
    if role not in ("customer", "farmer"):
        raise AuthError("You can sign up as a customer or a farmer.")
    if len(name) < 2:
        raise AuthError("Please enter your full name.")
    if not EMAIL_RE.match(email):
        raise AuthError("Please enter a valid email address.")
    if phone and not PHONE_RE.match(phone):
        raise AuthError("Phone number should have 10–13 digits.")
    if len(password) < 8:
        raise AuthError("Password must be at least 8 characters.")
    if role == "farmer" and not farm_name.strip():
        raise AuthError("Farmers need to give a farm name.")
    if db.query_one("SELECT 1 FROM users WHERE email = ?", (email,)):
        raise AuthError("An account with this email already exists.")
    with db.tx() as c:
        cur = c.execute(
            "INSERT INTO users(name,email,phone,password_hash,role,location,farm_name,verified) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (name, email, phone, hash_password(password), role, location.strip(),
             farm_name.strip() or None, 1 if role == "customer" else 0),
        )
        return cur.lastrowid


def login(email: str, password: str) -> dict:
    user = db.query_one("SELECT * FROM users WHERE email = ?", (email.strip().lower(),))
    if not user or not verify_password(password, user["password_hash"]):
        raise AuthError("Email or password is incorrect.")
    if not user["active"]:
        raise AuthError("This account has been suspended. Please contact support.")
    user.pop("password_hash")
    return user


def get_user(user_id: int) -> dict | None:
    user = db.query_one("SELECT * FROM users WHERE id = ?", (user_id,))
    if user:
        user.pop("password_hash")
    return user


def change_password(user_id: int, old: str, new: str) -> None:
    row = db.query_one("SELECT password_hash FROM users WHERE id = ?", (user_id,))
    if not row or not verify_password(old, row["password_hash"]):
        raise AuthError("Current password is incorrect.")
    if len(new) < 8:
        raise AuthError("New password must be at least 8 characters.")
    with db.tx() as c:
        c.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(new), user_id))
