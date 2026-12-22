"""Authentication helpers: password hashing, email validation, and sessions."""

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from backend.config import CAMPUS_EMAIL_DOMAIN

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
SESSION_TTL_DAYS = 14


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def hash_password(password: str, salt: Optional[str] = None):
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        120_000,
    ).hex()
    return digest, salt


def verify_password(password: str, expected_hash: str, salt: str) -> bool:
    digest, _ = hash_password(password, salt)
    return hmac.compare_digest(digest, expected_hash)


def validate_email(email: str, dev_mode: bool = False):
    cleaned = (email or "").strip().lower()
    if not cleaned or not EMAIL_REGEX.match(cleaned):
        return False, "Please enter a valid email address."
    if not dev_mode and not cleaned.endswith(f"@{CAMPUS_EMAIL_DOMAIN}"):
        return (
            False,
            f"Only @{CAMPUS_EMAIL_DOMAIN} college emails are allowed (enable Dev Mode to test with other emails).",
        )
    return True, cleaned


def create_session(conn, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc).replace(microsecond=0)
    expires = now + timedelta(days=SESSION_TTL_DAYS)
    conn.execute(
        "INSERT INTO sessions(token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
        (token, user_id, now.isoformat(), expires.isoformat()),
    )
    conn.commit()
    return token


def get_user_id_from_token(conn, token: Optional[str]) -> Optional[int]:
    if not token:
        return None
    row = conn.execute(
        "SELECT user_id, expires_at FROM sessions WHERE token = ?",
        (token.strip(),),
    ).fetchone()
    if not row:
        return None
    try:
        expires_at = datetime.fromisoformat(row["expires_at"])
        if expires_at < datetime.now(timezone.utc):
            conn.execute("DELETE FROM sessions WHERE token = ?", (token.strip(),))
            conn.commit()
            return None
    except ValueError:
        return None
    return int(row["user_id"])


def delete_session(conn, token: Optional[str]) -> None:
    if not token:
        return
    conn.execute("DELETE FROM sessions WHERE token = ?", (token.strip(),))
    conn.commit()
