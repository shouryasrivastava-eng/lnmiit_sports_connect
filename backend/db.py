"""SQLite database initialization and connection helpers."""

import sqlite3
from pathlib import Path
from backend.config import DATA_DIR, DB_PATH, UPLOADS_DIR


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    password_salt TEXT NOT NULL,
    full_name TEXT NOT NULL,
    roll_number TEXT DEFAULT '',
    bio TEXT DEFAULT '',
    batch TEXT DEFAULT 'Y24',
    branch TEXT DEFAULT 'CSE',
    hostel TEXT DEFAULT 'Hostel B Wing',
    preferred_time TEXT DEFAULT 'Evening',
    avatar_color TEXT DEFAULT '#0d9488',
    is_onboarded INTEGER DEFAULT 0,
    is_demo INTEGER DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_sports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    sport TEXT NOT NULL,
    skill_level TEXT NOT NULL,
    UNIQUE(user_id, sport),
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS friend_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id INTEGER NOT NULL,
    receiver_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending', -- pending | accepted | rejected
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(sender_id, receiver_id),
    CHECK(sender_id != receiver_id),
    FOREIGN KEY(sender_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY(receiver_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS courts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    sport TEXT NOT NULL,
    venue_group TEXT NOT NULL,
    name TEXT NOT NULL,
    short_name TEXT NOT NULL,
    capacity INTEGER NOT NULL,
    surface_note TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS slot_interest (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    court_id INTEGER NOT NULL,
    slot_date TEXT NOT NULL, -- YYYY-MM-DD
    slot_key TEXT NOT NULL,  -- e.g. 18:00-19:00 or 22:00-22:45
    user_id INTEGER NOT NULL,
    skill_level TEXT NOT NULL,
    note TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'willing', -- willing | waitlist
    created_at TEXT NOT NULL,
    UNIQUE(court_id, slot_date, slot_key, user_id),
    FOREIGN KEY(court_id) REFERENCES courts(id) ON DELETE CASCADE,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- UNIQUE(court_id, slot_date, slot_key) enforces zero double-booking per court & time slot.
CREATE TABLE IF NOT EXISTS lobbies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    court_id INTEGER NOT NULL,
    slot_date TEXT NOT NULL,
    slot_key TEXT NOT NULL,
    host_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    skill_level TEXT NOT NULL DEFAULT 'Any',
    max_players INTEGER NOT NULL,
    is_exclusive_booking INTEGER NOT NULL DEFAULT 0,
    notes TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'open', -- open | full | locked
    created_at TEXT NOT NULL,
    UNIQUE(court_id, slot_date, slot_key),
    FOREIGN KEY(court_id) REFERENCES courts(id) ON DELETE CASCADE,
    FOREIGN KEY(host_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS lobby_members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lobby_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    role TEXT NOT NULL DEFAULT 'player', -- host | player | waitlist
    joined_at TEXT NOT NULL,
    UNIQUE(lobby_id, user_id),
    FOREIGN KEY(lobby_id) REFERENCES lobbies(id) ON DELETE CASCADE,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chat_channels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT UNIQUE,
    type TEXT NOT NULL, -- public | sport | group | dm
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    sport TEXT,
    dm_key TEXT UNIQUE,
    created_by INTEGER,
    created_at TEXT NOT NULL,
    FOREIGN KEY(created_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS chat_members (
    channel_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    last_read_id INTEGER NOT NULL DEFAULT 0,
    joined_at TEXT NOT NULL,
    PRIMARY KEY(channel_id, user_id),
    FOREIGN KEY(channel_id) REFERENCES chat_channels(id) ON DELETE CASCADE,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel_id INTEGER NOT NULL,
    sender_id INTEGER NOT NULL,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(channel_id) REFERENCES chat_channels(id) ON DELETE CASCADE,
    FOREIGN KEY(sender_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS complaints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    court_id INTEGER NOT NULL,
    sport TEXT NOT NULL,
    reporter_id INTEGER NOT NULL,
    category TEXT NOT NULL,
    severity TEXT NOT NULL, -- Low | Medium | High | Critical
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    photo_url TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'Open', -- Open | In Review | Resolved
    resolution_note TEXT DEFAULT '',
    updated_by INTEGER,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(court_id) REFERENCES courts(id) ON DELETE CASCADE,
    FOREIGN KEY(reporter_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY(updated_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS complaint_upvotes (
    complaint_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY(complaint_id, user_id),
    FOREIGN KEY(complaint_id) REFERENCES complaints(id) ON DELETE CASCADE,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_slot_interest_lookup
    ON slot_interest(slot_date, court_id, slot_key);
CREATE INDEX IF NOT EXISTS idx_lobbies_lookup
    ON lobbies(slot_date, court_id, slot_key);
CREATE INDEX IF NOT EXISTS idx_chat_messages_channel
    ON chat_messages(channel_id, id);
CREATE INDEX IF NOT EXISTS idx_complaints_court_status
    ON complaints(court_id, status);
CREATE INDEX IF NOT EXISTS idx_friend_requests_users
    ON friend_requests(sender_id, receiver_id, status);
"""


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()
