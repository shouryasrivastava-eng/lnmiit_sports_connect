"""Utility helpers for validation, dates, and safe photo uploads."""

import base64
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path
from backend.config import UPLOADS_DIR

DATE_REGEX = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ALLOWED_IMAGE_TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/webp": ".webp",
    "image/gif": ".gif",
}
MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # 2 MB


def today_date_str() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def is_valid_date(value: str) -> bool:
    if not value or not DATE_REGEX.match(value):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def clamp_text(value, max_len: int = 500) -> str:
    if value is None:
        return ""
    return str(value).strip()[:max_len]


def save_data_uri_image(data_uri: str, uploads_dir: Path = UPLOADS_DIR):
    """Persist a base64 data URI image safely to disk and return its public URL."""
    if not data_uri:
        return ""
    if data_uri.startswith("/uploads/") or data_uri.startswith("sample:"):
        return data_uri
    match = re.match(r"^data:(image/[a-zA-Z0-9.+-]+);base64,(.+)$", data_uri, re.DOTALL)
    if not match:
        raise ValueError("Invalid image format. Please upload PNG, JPG, WebP, or GIF.")
    mime_type = match.group(1).lower()
    if mime_type not in ALLOWED_IMAGE_TYPES:
        raise ValueError("Unsupported image type. Use PNG, JPG, WebP, or GIF.")
    try:
        raw = base64.b64decode(match.group(2), validate=True)
    except Exception as exc:
        raise ValueError("Could not decode uploaded image.") from exc
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ValueError("Image must be 2 MB or smaller.")
    uploads_dir.mkdir(parents=True, exist_ok=True)
    filename = f"issue-{secrets.token_hex(8)}{ALLOWED_IMAGE_TYPES[mime_type]}"
    (uploads_dir / filename).write_bytes(raw)
    return f"/uploads/{filename}"


def make_dm_key(user_a: int, user_b: int) -> str:
    lo, hi = sorted([int(user_a), int(user_b)])
    return f"dm:{lo}:{hi}"


def initials_for_name(name: str) -> str:
    parts = [p for p in (name or "").strip().split() if p]
    if not parts:
        return "ST"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
