"""REST API handlers for LNMIIT SportsConnect."""

import sqlite3
from typing import Dict, List, Optional, Tuple
from urllib.parse import unquote

from backend.auth import (
    create_session,
    delete_session,
    get_user_id_from_token,
    hash_password,
    validate_email,
    verify_password,
)
from backend.config import (
    BATCHES,
    BRANCHES,
    CAMPUS_EMAIL_DOMAIN,
    COMPLAINT_CATEGORIES,
    COMPLAINT_SEVERITIES,
    COMPLAINT_STATUSES,
    HOSTELS,
    SKILL_LEVELS,
    SPORT_DISPLAY_NAMES,
    SPORTS,
    TIME_SLOTS,
    TIME_SLOTS_BY_KEY,
    UPLOADS_DIR,
)
from backend.utils import (
    clamp_text,
    initials_for_name,
    is_valid_date,
    make_dm_key,
    save_data_uri_image,
    today_date_str,
    utc_now_iso,
)

AVATAR_COLORS = [
    "#0d9488",
    "#4f46e5",
    "#ea580c",
    "#0284c7",
    "#db2777",
    "#059669",
    "#7c3aed",
    "#ca8a04",
]

SEVERITY_RANK = {"Low": 1, "Medium": 2, "High": 3, "Critical": 4}


class APIError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


# ---------------------------------------------------------------------------
# Serialization helpers
# ---------------------------------------------------------------------------

def _get_user_sports(conn, user_id: int) -> List[dict]:
    rows = conn.execute(
        "SELECT sport, skill_level FROM user_sports WHERE user_id = ? ORDER BY sport",
        (user_id,),
    ).fetchall()
    return [{"sport": r["sport"], "skill_level": r["skill_level"]} for r in rows]


def _get_user_sports_map(conn, user_ids: List[int]) -> Dict[int, List[dict]]:
    if not user_ids:
        return {}
    placeholders = ",".join("?" for _ in user_ids)
    rows = conn.execute(
        f"SELECT user_id, sport, skill_level FROM user_sports WHERE user_id IN ({placeholders}) ORDER BY sport",
        tuple(user_ids),
    ).fetchall()
    result: Dict[int, List[dict]] = {uid: [] for uid in user_ids}
    for r in rows:
        result[r["user_id"]].append({"sport": r["sport"], "skill_level": r["skill_level"]})
    return result


def serialize_user(conn, row, include_email: bool = False) -> dict:
    sports = _get_user_sports(conn, row["id"])
    data = {
        "id": row["id"],
        "full_name": row["full_name"],
        "initials": initials_for_name(row["full_name"]),
        "roll_number": row["roll_number"] or "",
        "bio": row["bio"] or "",
        "batch": row["batch"],
        "branch": row["branch"],
        "hostel": row["hostel"],
        "preferred_time": row["preferred_time"],
        "avatar_color": row["avatar_color"],
        "is_onboarded": bool(row["is_onboarded"]),
        "sports": sports,
        "created_at": row["created_at"],
    }
    if include_email:
        data["email"] = row["email"]
    return data


def _get_relationship_map(conn, viewer_id: int) -> Dict[int, dict]:
    rows = conn.execute(
        """
        SELECT id, sender_id, receiver_id, status
        FROM friend_requests
        WHERE sender_id = ? OR receiver_id = ?
        """,
        (viewer_id, viewer_id),
    ).fetchall()
    rel: Dict[int, dict] = {}
    for r in rows:
        if r["sender_id"] == viewer_id:
            other_id = r["receiver_id"]
            direction = "outgoing"
        else:
            other_id = r["sender_id"]
            direction = "incoming"
        if r["status"] == "accepted":
            state = "friends"
        elif r["status"] == "pending":
            state = "pending_sent" if direction == "outgoing" else "pending_received"
        else:
            state = "none"
        rel[other_id] = {"status": state, "request_id": r["id"], "raw_status": r["status"]}
    return rel


def _require_user(conn, token: Optional[str]) -> sqlite3.Row:
    uid = get_user_id_from_token(conn, token)
    if not uid:
        raise APIError("Authentication required. Please sign in.", status=401)
    row = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
    if not row:
        raise APIError("Session expired. Please sign in again.", status=401)
    return row


def _get_active_complaints_by_court(conn) -> Dict[int, List[dict]]:
    rows = conn.execute(
        """
        SELECT c.id, c.court_id, c.sport, c.category, c.severity, c.title,
               c.status, c.photo_url, c.created_at, u.full_name AS reporter_name
        FROM complaints c
        JOIN users u ON u.id = c.reporter_id
        WHERE c.status IN ('Open', 'In Review')
        ORDER BY c.created_at DESC
        """
    ).fetchall()
    by_court: Dict[int, List[dict]] = {}
    for r in rows:
        by_court.setdefault(r["court_id"], []).append(
            {
                "id": r["id"],
                "court_id": r["court_id"],
                "sport": r["sport"],
                "category": r["category"],
                "severity": r["severity"],
                "title": r["title"],
                "status": r["status"],
                "photo_url": r["photo_url"],
                "created_at": r["created_at"],
                "reporter_name": r["reporter_name"],
            }
        )
    return by_court


def _highest_severity(complaints: List[dict]) -> Optional[str]:
    if not complaints:
        return None
    return max(complaints, key=lambda c: SEVERITY_RANK.get(c["severity"], 0))["severity"]


def _serialize_court(row, active_complaints: Optional[List[dict]] = None) -> dict:
    alerts = active_complaints or []
    return {
        "id": row["id"],
        "slug": row["slug"],
        "sport": row["sport"],
        "venue_group": row["venue_group"],
        "name": row["name"],
        "short_name": row["short_name"],
        "capacity": row["capacity"],
        "surface_note": row["surface_note"],
        "active_issue_count": len(alerts),
        "max_issue_severity": _highest_severity(alerts),
        "active_issues": alerts,
    }


# ---------------------------------------------------------------------------
# Public / Meta / Auth
# ---------------------------------------------------------------------------

def handle_get_meta(conn, _query, _body, _token):
    active = _get_active_complaints_by_court(conn)
    court_rows = conn.execute("SELECT * FROM courts ORDER BY id").fetchall()
    return {
        "campus_domain": CAMPUS_EMAIL_DOMAIN,
        "sports": SPORTS,
        "sport_display_names": SPORT_DISPLAY_NAMES,
        "skill_levels": SKILL_LEVELS,
        "batches": BATCHES,
        "branches": BRANCHES,
        "hostels": HOSTELS,
        "venue_groups": ["Main Campus", "Hostel B Wing"],
        "time_slots": TIME_SLOTS,
        "complaint_categories": COMPLAINT_CATEGORIES,
        "complaint_severities": COMPLAINT_SEVERITIES,
        "complaint_statuses": COMPLAINT_STATUSES,
        "courts": [_serialize_court(r, active.get(r["id"], [])) for r in court_rows],
        "today": today_date_str(),
    }


def handle_demo_accounts(conn, _query, _body, _token):
    rows = conn.execute(
        "SELECT id, email, full_name, hostel, batch, branch, avatar_color FROM users WHERE is_demo = 1 ORDER BY id LIMIT 4"
    ).fetchall()
    sports_map = _get_user_sports_map(conn, [r["id"] for r in rows])
    return {
        "password_hint": "demo1234",
        "accounts": [
            {
                "id": r["id"],
                "email": r["email"],
                "full_name": r["full_name"],
                "initials": initials_for_name(r["full_name"]),
                "hostel": r["hostel"],
                "batch": r["batch"],
                "branch": r["branch"],
                "avatar_color": r["avatar_color"],
                "sports": sports_map.get(r["id"], []),
            }
            for r in rows
        ],
    }


def handle_register(conn, _query, body, _token):
    email_raw = body.get("email", "")
    password = body.get("password", "")
    full_name = clamp_text(body.get("full_name", ""), 80)
    dev_mode = bool(body.get("dev_mode", False))

    ok, email_or_err = validate_email(email_raw, dev_mode=dev_mode)
    if not ok:
        raise APIError(email_or_err, status=400)
    email = email_or_err
    if not password or len(str(password)) < 6:
        raise APIError("Password must be at least 6 characters.", status=400)
    if not full_name or len(full_name) < 2:
        raise APIError("Please enter your full name.", status=400)

    existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if existing:
        raise APIError("An account with this email already exists. Please sign in.", status=409)

    pw_hash, pw_salt = hash_password(str(password))
    count = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    color = AVATAR_COLORS[count % len(AVATAR_COLORS)]
    roll = clamp_text(body.get("roll_number", ""), 30).upper()
    if not roll and "@" in email:
        prefix = email.split("@")[0].upper()
        if any(ch.isdigit() for ch in prefix):
            roll = prefix[:12]

    now = utc_now_iso()
    cur = conn.execute(
        """
        INSERT INTO users(
            email, password_hash, password_salt, full_name, roll_number,
            bio, batch, branch, hostel, preferred_time, avatar_color,
            is_onboarded, is_demo, created_at
        )
        VALUES (?, ?, ?, ?, ?, '', 'Y24', 'CSE', 'Hostel B Wing', 'Evening', ?, 0, 0, ?)
        """,
        (email, pw_hash, pw_salt, full_name, roll, color, now),
    )
    user_id = cur.lastrowid
    token = create_session(conn, user_id)
    user_row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return {
        "token": token,
        "user": serialize_user(conn, user_row, include_email=True),
        "dev_mode_used": dev_mode and not email.endswith(f"@{CAMPUS_EMAIL_DOMAIN}"),
    }, 201


def handle_login(conn, _query, body, _token):
    email = clamp_text(body.get("email", ""), 160).lower()
    password = str(body.get("password", ""))
    if not email or not password:
        raise APIError("Please enter both email and password.", status=400)
    row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if not row or not verify_password(password, row["password_hash"], row["password_salt"]):
        raise APIError("Invalid email or password.", status=401)
    token = create_session(conn, row["id"])
    return {
        "token": token,
        "user": serialize_user(conn, row, include_email=True),
    }


def handle_logout(conn, _query, _body, token):
    delete_session(conn, token)
    return {"ok": True}


def handle_me(conn, _query, _body, token):
    user_row = _require_user(conn, token)
    return {"user": serialize_user(conn, user_row, include_email=True)}


def handle_update_profile(conn, _query, body, token):
    user_row = _require_user(conn, token)
    full_name = clamp_text(body.get("full_name", user_row["full_name"]), 80)
    if len(full_name) < 2:
        raise APIError("Full name must be at least 2 characters.", status=400)
    roll_number = clamp_text(body.get("roll_number", user_row["roll_number"]), 30).upper()
    bio = clamp_text(body.get("bio", user_row["bio"]), 360)
    batch = clamp_text(body.get("batch", user_row["batch"]), 20)
    branch = clamp_text(body.get("branch", user_row["branch"]), 20)
    hostel = clamp_text(body.get("hostel", user_row["hostel"]), 40)
    preferred_time = clamp_text(body.get("preferred_time", user_row["preferred_time"]), 30)
    avatar_color = clamp_text(body.get("avatar_color", user_row["avatar_color"]), 20)
    if avatar_color not in AVATAR_COLORS:
        avatar_color = user_row["avatar_color"]

    sports_input = body.get("sports", None)
    if sports_input is not None:
        if not isinstance(sports_input, list):
            raise APIError("Sports must be a list of {sport, skill_level}.", status=400)
        valid_pairs = []
        seen = set()
        for item in sports_input:
            if not isinstance(item, dict):
                continue
            sport = clamp_text(item.get("sport", ""), 40)
            level = clamp_text(item.get("skill_level", "Intermediate"), 40)
            if sport not in SPORTS or sport in seen:
                continue
            if level not in SKILL_LEVELS:
                level = "Intermediate"
            seen.add(sport)
            valid_pairs.append((sport, level))
        conn.execute("DELETE FROM user_sports WHERE user_id = ?", (user_row["id"],))
        for sport, level in valid_pairs:
            conn.execute(
                "INSERT INTO user_sports(user_id, sport, skill_level) VALUES (?, ?, ?)",
                (user_row["id"], sport, level),
            )

    conn.execute(
        """
        UPDATE users
        SET full_name = ?, roll_number = ?, bio = ?, batch = ?, branch = ?,
            hostel = ?, preferred_time = ?, avatar_color = ?, is_onboarded = 1
        WHERE id = ?
        """,
        (
            full_name,
            roll_number,
            bio,
            batch,
            branch,
            hostel,
            preferred_time,
            avatar_color,
            user_row["id"],
        ),
    )
    conn.commit()
    updated = conn.execute("SELECT * FROM users WHERE id = ?", (user_row["id"],)).fetchone()
    return {"user": serialize_user(conn, updated, include_email=True)}


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

def handle_dashboard(conn, _query, _body, token):
    user = _require_user(conn, token)
    uid = user["id"]
    today = today_date_str()

    # Counts
    players_today = conn.execute(
        "SELECT COUNT(DISTINCT user_id) AS c FROM slot_interest WHERE slot_date = ?",
        (today,),
    ).fetchone()["c"]
    open_lobbies = conn.execute(
        "SELECT COUNT(*) AS c FROM lobbies WHERE slot_date >= ? AND status = 'open'",
        (today,),
    ).fetchone()["c"]
    active_issues = conn.execute(
        "SELECT COUNT(*) AS c FROM complaints WHERE status IN ('Open', 'In Review')"
    ).fetchone()["c"]
    friends_count = conn.execute(
        """
        SELECT COUNT(*) AS c FROM friend_requests
        WHERE status = 'accepted' AND (sender_id = ? OR receiver_id = ?)
        """,
        (uid, uid),
    ).fetchone()["c"]
    pending_incoming = conn.execute(
        "SELECT COUNT(*) AS c FROM friend_requests WHERE receiver_id = ? AND status = 'pending'",
        (uid,),
    ).fetchone()["c"]

    # My upcoming lobbies
    my_lobbies_rows = conn.execute(
        """
        SELECT l.*, c.name AS court_name, c.sport, c.venue_group,
               lm.role AS my_role,
               (SELECT COUNT(*) FROM lobby_members m WHERE m.lobby_id = l.id AND m.role != 'waitlist') AS player_count,
               (SELECT COUNT(*) FROM lobby_members m WHERE m.lobby_id = l.id AND m.role = 'waitlist') AS waitlist_count
        FROM lobby_members lm
        JOIN lobbies l ON l.id = lm.lobby_id
        JOIN courts c ON c.id = l.court_id
        WHERE lm.user_id = ? AND l.slot_date >= ?
        ORDER BY l.slot_date ASC, l.slot_key ASC
        LIMIT 6
        """,
        (uid, today),
    ).fetchall()
    my_lobbies = [
        {
            "id": r["id"],
            "title": r["title"],
            "court_id": r["court_id"],
            "court_name": r["court_name"],
            "sport": r["sport"],
            "venue_group": r["venue_group"],
            "slot_date": r["slot_date"],
            "slot_key": r["slot_key"],
            "slot_label": TIME_SLOTS_BY_KEY.get(r["slot_key"], {}).get("label", r["slot_key"]),
            "is_closing": TIME_SLOTS_BY_KEY.get(r["slot_key"], {}).get("is_closing", False),
            "my_role": r["my_role"],
            "skill_level": r["skill_level"],
            "player_count": r["player_count"],
            "waitlist_count": r["waitlist_count"],
            "max_players": r["max_players"],
            "status": r["status"],
        }
        for r in my_lobbies_rows
    ]

    # Active alerts
    alert_rows = conn.execute(
        """
        SELECT comp.id, comp.title, comp.severity, comp.status, comp.sport,
               comp.created_at, c.name AS court_name, c.venue_group
        FROM complaints comp
        JOIN courts c ON c.id = comp.court_id
        WHERE comp.status IN ('Open', 'In Review')
        ORDER BY
            CASE comp.severity WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END,
            comp.created_at DESC
        LIMIT 4
        """
    ).fetchall()

    # Hot open lobbies campus-wide
    hot_rows = conn.execute(
        """
        SELECT l.*, c.name AS court_name, c.sport, c.venue_group,
               u.full_name AS host_name,
               (SELECT COUNT(*) FROM lobby_members m WHERE m.lobby_id = l.id AND m.role != 'waitlist') AS player_count
        FROM lobbies l
        JOIN courts c ON c.id = l.court_id
        JOIN users u ON u.id = l.host_id
        WHERE l.slot_date >= ?
        ORDER BY l.slot_date ASC, l.slot_key ASC
        LIMIT 5
        """,
        (today,),
    ).fetchall()

    # Recent unread chats count
    unread_total = _compute_total_unread(conn, uid)

    return {
        "stats": {
            "players_today": players_today,
            "open_lobbies": open_lobbies,
            "active_issues": active_issues,
            "friends_count": friends_count,
            "pending_incoming": pending_incoming,
            "unread_messages": unread_total,
            "total_courts": conn.execute("SELECT COUNT(*) AS c FROM courts").fetchone()["c"],
        },
        "my_lobbies": my_lobbies,
        "hot_lobbies": [
            {
                "id": r["id"],
                "title": r["title"],
                "court_id": r["court_id"],
                "court_name": r["court_name"],
                "sport": r["sport"],
                "venue_group": r["venue_group"],
                "slot_date": r["slot_date"],
                "slot_key": r["slot_key"],
                "slot_label": TIME_SLOTS_BY_KEY.get(r["slot_key"], {}).get("label", r["slot_key"]),
                "is_closing": TIME_SLOTS_BY_KEY.get(r["slot_key"], {}).get("is_closing", False),
                "host_name": r["host_name"],
                "skill_level": r["skill_level"],
                "player_count": r["player_count"],
                "max_players": r["max_players"],
                "status": r["status"],
            }
            for r in hot_rows
        ],
        "active_alerts": [dict(r) for r in alert_rows],
    }


# ---------------------------------------------------------------------------
# Students & Friends
# ---------------------------------------------------------------------------

def handle_search_students(conn, query, _body, token):
    viewer = _require_user(conn, token)
    q = clamp_text(query.get("q", ""), 80).lower()
    sport = clamp_text(query.get("sport", ""), 40)
    level = clamp_text(query.get("level", ""), 40)
    hostel = clamp_text(query.get("hostel", ""), 40)
    batch = clamp_text(query.get("batch", ""), 20)

    sql = "SELECT DISTINCT u.* FROM users u"
    joins = []
    where = ["u.id != ?"]
    params: List = [viewer["id"]]

    if sport or level:
        joins.append("JOIN user_sports us ON us.user_id = u.id")
        if sport:
            where.append("us.sport = ?")
            params.append(sport)
        if level:
            where.append("us.skill_level = ?")
            params.append(level)
    if hostel:
        where.append("u.hostel = ?")
        params.append(hostel)
    if batch:
        where.append("u.batch = ?")
        params.append(batch)
    if q:
        like = f"%{q}%"
        where.append("(LOWER(u.full_name) LIKE ? OR LOWER(u.roll_number) LIKE ? OR LOWER(u.bio) LIKE ? OR LOWER(u.branch) LIKE ?)")
        params.extend([like, like, like, like])

    full_sql = f"{sql} {' '.join(joins)} WHERE {' AND '.join(where)} ORDER BY u.full_name"
    rows = conn.execute(full_sql, tuple(params)).fetchall()
    sports_map = _get_user_sports_map(conn, [r["id"] for r in rows])
    rel_map = _get_relationship_map(conn, viewer["id"])

    students = []
    for r in rows:
        rel = rel_map.get(r["id"], {"status": "none", "request_id": None})
        students.append(
            {
                "id": r["id"],
                "full_name": r["full_name"],
                "initials": initials_for_name(r["full_name"]),
                "roll_number": r["roll_number"],
                "bio": r["bio"],
                "batch": r["batch"],
                "branch": r["branch"],
                "hostel": r["hostel"],
                "preferred_time": r["preferred_time"],
                "avatar_color": r["avatar_color"],
                "sports": sports_map.get(r["id"], []),
                "friend_status": rel["status"],
                "request_id": rel["request_id"],
            }
        )
    return {"students": students}


def handle_get_friends(conn, _query, _body, token):
    viewer = _require_user(conn, token)
    uid = viewer["id"]
    rows = conn.execute(
        """
        SELECT fr.id AS request_id, fr.sender_id, fr.receiver_id, fr.status, fr.updated_at,
               u.*
        FROM friend_requests fr
        JOIN users u ON u.id = CASE WHEN fr.sender_id = ? THEN fr.receiver_id ELSE fr.sender_id END
        WHERE (fr.sender_id = ? OR fr.receiver_id = ?) AND fr.status IN ('accepted', 'pending')
        ORDER BY fr.updated_at DESC
        """,
        (uid, uid, uid),
    ).fetchall()
    sports_map = _get_user_sports_map(conn, [r["id"] for r in rows])

    friends, incoming, outgoing = [], [], []
    for r in rows:
        entry = {
            "id": r["id"],
            "request_id": r["request_id"],
            "full_name": r["full_name"],
            "initials": initials_for_name(r["full_name"]),
            "roll_number": r["roll_number"],
            "bio": r["bio"],
            "batch": r["batch"],
            "branch": r["branch"],
            "hostel": r["hostel"],
            "preferred_time": r["preferred_time"],
            "avatar_color": r["avatar_color"],
            "sports": sports_map.get(r["id"], []),
            "updated_at": r["updated_at"],
        }
        if r["status"] == "accepted":
            friends.append(entry)
        elif r["receiver_id"] == uid:
            incoming.append(entry)
        else:
            outgoing.append(entry)

    return {"friends": friends, "incoming": incoming, "outgoing": outgoing}


def handle_send_friend_request(conn, _query, body, token):
    viewer = _require_user(conn, token)
    try:
        receiver_id = int(body.get("receiver_id"))
    except (TypeError, ValueError):
        raise APIError("Invalid student ID.", status=400)
    if receiver_id == viewer["id"]:
        raise APIError("You cannot send a friend request to yourself.", status=400)
    target = conn.execute("SELECT id, full_name FROM users WHERE id = ?", (receiver_id,)).fetchone()
    if not target:
        raise APIError("Student not found.", status=404)

    existing = conn.execute(
        """
        SELECT * FROM friend_requests
        WHERE (sender_id = ? AND receiver_id = ?) OR (sender_id = ? AND receiver_id = ?)
        """,
        (viewer["id"], receiver_id, receiver_id, viewer["id"]),
    ).fetchone()
    now = utc_now_iso()
    if existing:
        if existing["status"] == "accepted":
            return {"status": "friends", "request_id": existing["id"]}
        if existing["status"] == "pending":
            # If the other user already sent a request, auto-accept!
            if existing["sender_id"] == receiver_id:
                conn.execute(
                    "UPDATE friend_requests SET status = 'accepted', updated_at = ? WHERE id = ?",
                    (now, existing["id"]),
                )
                conn.commit()
                return {"status": "friends", "request_id": existing["id"], "message": "Friend request accepted!"}
            return {"status": "pending_sent", "request_id": existing["id"]}
        # Rejected previously — allow re-sending cleanly
        conn.execute(
            "DELETE FROM friend_requests WHERE id = ?",
            (existing["id"],),
        )

    cur = conn.execute(
        """
        INSERT INTO friend_requests(sender_id, receiver_id, status, created_at, updated_at)
        VALUES (?, ?, 'pending', ?, ?)
        """,
        (viewer["id"], receiver_id, now, now),
    )
    conn.commit()
    return {"status": "pending_sent", "request_id": cur.lastrowid}, 201


def handle_respond_friend_request(conn, _query, body, token):
    viewer = _require_user(conn, token)
    try:
        request_id = int(body.get("request_id"))
    except (TypeError, ValueError):
        raise APIError("Invalid request ID.", status=400)
    action = clamp_text(body.get("action", ""), 20).lower()
    if action not in ("accept", "reject", "cancel"):
        raise APIError("Action must be accept, reject, or cancel.", status=400)

    req = conn.execute("SELECT * FROM friend_requests WHERE id = ?", (request_id,)).fetchone()
    if not req:
        raise APIError("Friend request not found.", status=404)

    now = utc_now_iso()
    if action == "cancel":
        if req["sender_id"] != viewer["id"] or req["status"] != "pending":
            raise APIError("You can only cancel your own outgoing pending requests.", status=403)
        conn.execute("DELETE FROM friend_requests WHERE id = ?", (request_id,))
        conn.commit()
        return {"status": "none"}

    if req["receiver_id"] != viewer["id"]:
        raise APIError("Only the recipient can respond to this request.", status=403)
    new_status = "accepted" if action == "accept" else "rejected"
    conn.execute(
        "UPDATE friend_requests SET status = ?, updated_at = ? WHERE id = ?",
        (new_status, now, request_id),
    )
    conn.commit()
    return {"status": "friends" if new_status == "accepted" else "none"}


def handle_remove_friend(conn, friend_id_str: str, token):
    viewer = _require_user(conn, token)
    try:
        other_id = int(friend_id_str)
    except ValueError:
        raise APIError("Invalid friend ID.", status=400)
    conn.execute(
        """
        DELETE FROM friend_requests
        WHERE status = 'accepted'
          AND ((sender_id = ? AND receiver_id = ?) OR (sender_id = ? AND receiver_id = ?))
        """,
        (viewer["id"], other_id, other_id, viewer["id"]),
    )
    conn.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# Courts, Time Slots, Willing-to-Play & Lobbies
# ---------------------------------------------------------------------------

def handle_get_courts(conn, _query, _body, token):
    _require_user(conn, token)
    active = _get_active_complaints_by_court(conn)
    rows = conn.execute("SELECT * FROM courts ORDER BY id").fetchall()
    return {"courts": [_serialize_court(r, active.get(r["id"], [])) for r in rows]}


def handle_get_schedule(conn, query, _body, token):
    viewer = _require_user(conn, token)
    slot_date = clamp_text(query.get("date", today_date_str()), 12)
    if not is_valid_date(slot_date):
        slot_date = today_date_str()
    sport = clamp_text(query.get("sport", ""), 40)
    venue_group = clamp_text(query.get("venue_group", ""), 40)
    court_id_param = clamp_text(query.get("court_id", ""), 16)
    skill_filter = clamp_text(query.get("skill_level", ""), 40)

    where = []
    params: List = []
    if sport:
        where.append("sport = ?")
        params.append(sport)
    if venue_group:
        where.append("venue_group = ?")
        params.append(venue_group)
    if court_id_param:
        try:
            where.append("id = ?")
            params.append(int(court_id_param))
        except ValueError:
            pass

    court_sql = "SELECT * FROM courts"
    if where:
        court_sql += " WHERE " + " AND ".join(where)
    court_sql += " ORDER BY id"
    court_rows = conn.execute(court_sql, tuple(params)).fetchall()
    court_ids = [r["id"] for r in court_rows]
    active_complaints = _get_active_complaints_by_court(conn)
    rel_map = _get_relationship_map(conn, viewer["id"])

    if not court_ids:
        return {
            "date": slot_date,
            "time_slots": TIME_SLOTS,
            "courts": [],
            "slots": {},
        }

    placeholders = ",".join("?" for _ in court_ids)

    # Load all interests for date + selected courts
    interest_rows = conn.execute(
        f"""
        SELECT si.*, u.full_name, u.hostel, u.batch, u.branch, u.avatar_color, u.roll_number
        FROM slot_interest si
        JOIN users u ON u.id = si.user_id
        WHERE si.slot_date = ? AND si.court_id IN ({placeholders})
        ORDER BY si.created_at ASC
        """,
        tuple([slot_date] + court_ids),
    ).fetchall()

    # Load all lobbies & members for date + selected courts
    lobby_rows = conn.execute(
        f"""
        SELECT l.*, u.full_name AS host_name
        FROM lobbies l
        JOIN users u ON u.id = l.host_id
        WHERE l.slot_date = ? AND l.court_id IN ({placeholders})
        """,
        tuple([slot_date] + court_ids),
    ).fetchall()
    lobby_ids = [r["id"] for r in lobby_rows]
    members_by_lobby: Dict[int, List[dict]] = {lid: [] for lid in lobby_ids}
    if lobby_ids:
        lp = ",".join("?" for _ in lobby_ids)
        m_rows = conn.execute(
            f"""
            SELECT lm.lobby_id, lm.user_id, lm.role, lm.joined_at,
                   u.full_name, u.hostel, u.batch, u.branch, u.avatar_color
            FROM lobby_members lm
            JOIN users u ON u.id = lm.user_id
            WHERE lm.lobby_id IN ({lp})
            ORDER BY CASE lm.role WHEN 'host' THEN 0 WHEN 'player' THEN 1 ELSE 2 END, lm.joined_at ASC
            """,
            tuple(lobby_ids),
        ).fetchall()
        user_ids_for_sports = list({m["user_id"] for m in m_rows})
        sports_map = _get_user_sports_map(conn, user_ids_for_sports)
        for m in m_rows:
            rel = rel_map.get(m["user_id"], {"status": "none"})
            members_by_lobby[m["lobby_id"]].append(
                {
                    "user_id": m["user_id"],
                    "full_name": m["full_name"],
                    "initials": initials_for_name(m["full_name"]),
                    "hostel": m["hostel"],
                    "batch": m["batch"],
                    "branch": m["branch"],
                    "avatar_color": m["avatar_color"],
                    "role": m["role"],
                    "is_self": m["user_id"] == viewer["id"],
                    "is_friend": rel["status"] == "friends",
                    "friend_status": rel["status"],
                    "sports": sports_map.get(m["user_id"], []),
                }
            )

    lobbies_by_key: Dict[str, dict] = {}
    for l in lobby_rows:
        members = members_by_lobby.get(l["id"], [])
        players = [m for m in members if m["role"] != "waitlist"]
        waitlist = [m for m in members if m["role"] == "waitlist"]
        my_entry = next((m for m in members if m["is_self"]), None)
        derived_status = l["status"]
        if l["is_exclusive_booking"] and len(players) >= l["max_players"]:
            derived_status = "full"
        elif len(players) >= l["max_players"]:
            derived_status = "full"
        lobbies_by_key[f"{l['court_id']}|{l['slot_key']}"] = {
            "id": l["id"],
            "court_id": l["court_id"],
            "slot_date": l["slot_date"],
            "slot_key": l["slot_key"],
            "host_id": l["host_id"],
            "host_name": l["host_name"],
            "title": l["title"],
            "skill_level": l["skill_level"],
            "max_players": l["max_players"],
            "is_exclusive_booking": bool(l["is_exclusive_booking"]),
            "notes": l["notes"],
            "status": derived_status,
            "players": players,
            "waitlist": waitlist,
            "player_count": len(players),
            "waitlist_count": len(waitlist),
            "my_role": my_entry["role"] if my_entry else None,
        }

    interests_by_key: Dict[str, List[dict]] = {}
    for r in interest_rows:
        key = f"{r['court_id']}|{r['slot_key']}"
        rel = rel_map.get(r["user_id"], {"status": "none"})
        interests_by_key.setdefault(key, []).append(
            {
                "id": r["id"],
                "user_id": r["user_id"],
                "full_name": r["full_name"],
                "initials": initials_for_name(r["full_name"]),
                "roll_number": r["roll_number"],
                "hostel": r["hostel"],
                "batch": r["batch"],
                "branch": r["branch"],
                "avatar_color": r["avatar_color"],
                "skill_level": r["skill_level"],
                "note": r["note"],
                "status": r["status"],
                "is_self": r["user_id"] == viewer["id"],
                "is_friend": rel["status"] == "friends",
                "friend_status": rel["status"],
            }
        )

    # Assemble slot cells
    slots_map: Dict[str, dict] = {}
    for c in court_rows:
        cid = c["id"]
        c_alerts = active_complaints.get(cid, [])
        for ts in TIME_SLOTS:
            skey = ts["slot_key"]
            cell_key = f"{cid}|{skey}"
            interested = interests_by_key.get(cell_key, [])
            lobby = lobbies_by_key.get(cell_key)
            matches_skill = True
            if skill_filter:
                interest_match = any(p["skill_level"] == skill_filter for p in interested)
                lobby_match = lobby is not None and (
                    lobby["skill_level"] in (skill_filter, "Any")
                )
                matches_skill = interest_match or lobby_match
            is_willing = any(p["is_self"] for p in interested)
            is_in_lobby = lobby is not None and lobby["my_role"] is not None
            friend_count = len(
                {
                    p["user_id"]
                    for p in interested
                    if p["is_friend"]
                }
                | {
                    m["user_id"]
                    for m in (lobby["players"] if lobby else [])
                    if m["is_friend"]
                }
            )
            if lobby and lobby["status"] == "full":
                state = "full"
            elif lobby and lobby["status"] == "locked":
                state = "locked"
            elif lobby:
                state = "lobby_open"
            elif interested:
                state = "interested"
            else:
                state = "open"

            slots_map[cell_key] = {
                "court_id": cid,
                "slot_key": skey,
                "state": state,
                "interested": interested,
                "interested_count": len(interested),
                "lobby": lobby,
                "is_willing": is_willing,
                "is_in_lobby": is_in_lobby,
                "friend_count": friend_count,
                "matches_skill": matches_skill,
                "has_issue": len(c_alerts) > 0,
                "max_issue_severity": _highest_severity(c_alerts),
            }

    return {
        "date": slot_date,
        "time_slots": TIME_SLOTS,
        "courts": [_serialize_court(r, active_complaints.get(r["id"], [])) for r in court_rows],
        "slots": slots_map,
    }


def _default_skill_for_court(conn, user_id: int, sport: str) -> str:
    row = conn.execute(
        "SELECT skill_level FROM user_sports WHERE user_id = ? AND sport = ?",
        (user_id, sport),
    ).fetchone()
    return row["skill_level"] if row else "Intermediate"


def handle_set_interest(conn, _query, body, token):
    viewer = _require_user(conn, token)
    try:
        court_id = int(body.get("court_id"))
    except (TypeError, ValueError):
        raise APIError("Invalid court ID.", status=400)
    slot_date = clamp_text(body.get("slot_date", ""), 12)
    slot_key = clamp_text(body.get("slot_key", ""), 20)
    note = clamp_text(body.get("note", ""), 140)
    if not is_valid_date(slot_date):
        raise APIError("Invalid date format (expected YYYY-MM-DD).", status=400)
    if slot_key not in TIME_SLOTS_BY_KEY:
        raise APIError("Invalid time slot.", status=400)
    court = conn.execute("SELECT * FROM courts WHERE id = ?", (court_id,)).fetchone()
    if not court:
        raise APIError("Court not found.", status=404)

    skill_level = clamp_text(body.get("skill_level", ""), 40)
    if skill_level not in SKILL_LEVELS:
        skill_level = _default_skill_for_court(conn, viewer["id"], court["sport"])

    existing_count = conn.execute(
        "SELECT COUNT(*) AS c FROM slot_interest WHERE court_id = ? AND slot_date = ? AND slot_key = ? AND user_id != ?",
        (court_id, slot_date, slot_key, viewer["id"]),
    ).fetchone()["c"]
    status = "waitlist" if existing_count >= court["capacity"] else "willing"

    conn.execute(
        """
        INSERT INTO slot_interest(court_id, slot_date, slot_key, user_id, skill_level, note, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(court_id, slot_date, slot_key, user_id) DO UPDATE SET
            skill_level = excluded.skill_level,
            note = excluded.note
        """,
        (court_id, slot_date, slot_key, viewer["id"], skill_level, note, status, utc_now_iso()),
    )
    conn.commit()
    return {"ok": True, "status": status, "skill_level": skill_level}


def handle_remove_interest(conn, query, body, token):
    viewer = _require_user(conn, token)
    try:
        court_id = int(body.get("court_id") or query.get("court_id"))
    except (TypeError, ValueError):
        raise APIError("Invalid court ID.", status=400)
    slot_date = clamp_text(body.get("slot_date") or query.get("slot_date", ""), 12)
    slot_key = clamp_text(body.get("slot_key") or query.get("slot_key", ""), 20)
    conn.execute(
        "DELETE FROM slot_interest WHERE court_id = ? AND slot_date = ? AND slot_key = ? AND user_id = ?",
        (court_id, slot_date, slot_key, viewer["id"]),
    )
    conn.commit()
    return {"ok": True}


def handle_create_lobby(conn, _query, body, token):
    viewer = _require_user(conn, token)
    try:
        court_id = int(body.get("court_id"))
    except (TypeError, ValueError):
        raise APIError("Invalid court ID.", status=400)
    slot_date = clamp_text(body.get("slot_date", ""), 12)
    slot_key = clamp_text(body.get("slot_key", ""), 20)
    title = clamp_text(body.get("title", ""), 80)
    notes = clamp_text(body.get("notes", ""), 240)
    skill_level = clamp_text(body.get("skill_level", "Any"), 40)
    is_exclusive = 1 if body.get("is_exclusive_booking") else 0

    if not is_valid_date(slot_date):
        raise APIError("Invalid date.", status=400)
    if slot_key not in TIME_SLOTS_BY_KEY:
        raise APIError("Invalid time slot.", status=400)
    if not title or len(title) < 3:
        raise APIError("Please give your lobby a short title (at least 3 chars).", status=400)
    if skill_level != "Any" and skill_level not in SKILL_LEVELS:
        skill_level = "Any"

    court = conn.execute("SELECT * FROM courts WHERE id = ?", (court_id,)).fetchone()
    if not court:
        raise APIError("Court not found.", status=404)

    try:
        max_players = int(body.get("max_players") or court["capacity"])
    except (TypeError, ValueError):
        max_players = court["capacity"]
    max_players = max(2, min(max_players, court["capacity"]))

    now = utc_now_iso()
    try:
        cur = conn.execute(
            """
            INSERT INTO lobbies(
                court_id, slot_date, slot_key, host_id, title, skill_level,
                max_players, is_exclusive_booking, notes, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                court_id,
                slot_date,
                slot_key,
                viewer["id"],
                title,
                skill_level,
                max_players,
                is_exclusive,
                notes,
                "locked" if is_exclusive and max_players == 1 else "open",
                now,
            ),
        )
    except sqlite3.IntegrityError:
        raise APIError(
            "This court and time slot already has an active lobby/booking. Join it or pick another court/slot.",
            status=409,
        )

    lobby_id = cur.lastrowid
    conn.execute(
        "INSERT INTO lobby_members(lobby_id, user_id, role, joined_at) VALUES (?, ?, 'host', ?)",
        (lobby_id, viewer["id"], now),
    )
    # Also mark host as willing to play if not already
    host_skill = _default_skill_for_court(conn, viewer["id"], court["sport"])
    conn.execute(
        """
        INSERT OR IGNORE INTO slot_interest(court_id, slot_date, slot_key, user_id, skill_level, note, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, 'willing', ?)
        """,
        (court_id, slot_date, slot_key, viewer["id"], host_skill, f"Hosting: {title}", now),
    )
    conn.commit()
    return {"id": lobby_id, "ok": True}, 201


def handle_join_lobby(conn, lobby_id_str: str, token):
    viewer = _require_user(conn, token)
    try:
        lobby_id = int(lobby_id_str)
    except ValueError:
        raise APIError("Invalid lobby ID.", status=400)
    lobby = conn.execute(
        """
        SELECT l.*, c.sport
        FROM lobbies l JOIN courts c ON c.id = l.court_id
        WHERE l.id = ?
        """,
        (lobby_id,),
    ).fetchone()
    if not lobby:
        raise APIError("Lobby not found.", status=404)

    existing = conn.execute(
        "SELECT role FROM lobby_members WHERE lobby_id = ? AND user_id = ?",
        (lobby_id, viewer["id"]),
    ).fetchone()
    if existing:
        return {"ok": True, "role": existing["role"], "message": "Already in this lobby."}

    active_count = conn.execute(
        "SELECT COUNT(*) AS c FROM lobby_members WHERE lobby_id = ? AND role != 'waitlist'",
        (lobby_id,),
    ).fetchone()["c"]
    role = "waitlist" if active_count >= lobby["max_players"] else "player"
    now = utc_now_iso()
    conn.execute(
        "INSERT INTO lobby_members(lobby_id, user_id, role, joined_at) VALUES (?, ?, ?, ?)",
        (lobby_id, viewer["id"], role, now),
    )
    if role == "player" and active_count + 1 >= lobby["max_players"]:
        conn.execute("UPDATE lobbies SET status = 'full' WHERE id = ?", (lobby_id,))

    # Ensure interest reflects player/waitlist status
    user_skill = _default_skill_for_court(conn, viewer["id"], lobby["sport"])
    conn.execute(
        """
        INSERT INTO slot_interest(court_id, slot_date, slot_key, user_id, skill_level, note, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(court_id, slot_date, slot_key, user_id) DO UPDATE SET status = excluded.status
        """,
        (
            lobby["court_id"],
            lobby["slot_date"],
            lobby["slot_key"],
            viewer["id"],
            user_skill,
            f"Joined lobby: {lobby['title']}",
            "waitlist" if role == "waitlist" else "willing",
            now,
        ),
    )
    conn.commit()
    return {
        "ok": True,
        "role": role,
        "message": "Added to waitlist — you'll be promoted if a spot opens." if role == "waitlist" else "Joined lobby!",
    }


def handle_leave_lobby(conn, lobby_id_str: str, token):
    viewer = _require_user(conn, token)
    try:
        lobby_id = int(lobby_id_str)
    except ValueError:
        raise APIError("Invalid lobby ID.", status=400)
    lobby = conn.execute("SELECT * FROM lobbies WHERE id = ?", (lobby_id,)).fetchone()
    if not lobby:
        raise APIError("Lobby not found.", status=404)
    member = conn.execute(
        "SELECT * FROM lobby_members WHERE lobby_id = ? AND user_id = ?",
        (lobby_id, viewer["id"]),
    ).fetchone()
    if not member:
        raise APIError("You are not in this lobby.", status=400)
    if member["role"] == "host":
        # Host leaving cancels the lobby cleanly
        conn.execute("DELETE FROM lobbies WHERE id = ?", (lobby_id,))
        conn.commit()
        return {"ok": True, "lobby_cancelled": True}

    was_active = member["role"] == "player"
    conn.execute(
        "DELETE FROM lobby_members WHERE lobby_id = ? AND user_id = ?",
        (lobby_id, viewer["id"]),
    )
    promoted = None
    if was_active:
        next_wait = conn.execute(
            "SELECT * FROM lobby_members WHERE lobby_id = ? AND role = 'waitlist' ORDER BY joined_at ASC LIMIT 1",
            (lobby_id,),
        ).fetchone()
        if next_wait:
            conn.execute(
                "UPDATE lobby_members SET role = 'player' WHERE id = ?",
                (next_wait["id"],),
            )
            conn.execute(
                "UPDATE slot_interest SET status = 'willing' WHERE court_id = ? AND slot_date = ? AND slot_key = ? AND user_id = ?",
                (lobby["court_id"], lobby["slot_date"], lobby["slot_key"], next_wait["user_id"]),
            )
            promoted = next_wait["user_id"]
        else:
            conn.execute("UPDATE lobbies SET status = 'open' WHERE id = ?", (lobby_id,))

    conn.commit()
    return {"ok": True, "promoted_user_id": promoted}


def handle_delete_lobby(conn, lobby_id_str: str, token):
    viewer = _require_user(conn, token)
    try:
        lobby_id = int(lobby_id_str)
    except ValueError:
        raise APIError("Invalid lobby ID.", status=400)
    lobby = conn.execute("SELECT * FROM lobbies WHERE id = ?", (lobby_id,)).fetchone()
    if not lobby:
        raise APIError("Lobby not found.", status=404)
    if lobby["host_id"] != viewer["id"]:
        raise APIError("Only the lobby host can cancel this lobby.", status=403)
    conn.execute("DELETE FROM lobbies WHERE id = ?", (lobby_id,))
    conn.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# Chat: Public Lounge, Sport Channels, Private Groups, Direct Messages
# ---------------------------------------------------------------------------

def _ensure_membership(conn, channel_id: int, user_id: int):
    conn.execute(
        "INSERT OR IGNORE INTO chat_members(channel_id, user_id, last_read_id, joined_at) VALUES (?, ?, 0, ?)",
        (channel_id, user_id, utc_now_iso()),
    )


def _compute_total_unread(conn, user_id: int) -> int:
    rows = conn.execute(
        """
        SELECT ch.id, COALESCE(cm.last_read_id, 0) AS last_read_id,
               (SELECT COUNT(*) FROM chat_messages m
                WHERE m.channel_id = ch.id AND m.id > COALESCE(cm.last_read_id, 0) AND m.sender_id != ?) AS unread
        FROM chat_channels ch
        LEFT JOIN chat_members cm ON cm.channel_id = ch.id AND cm.user_id = ?
        WHERE ch.type IN ('public', 'sport')
           OR EXISTS (SELECT 1 FROM chat_members m2 WHERE m2.channel_id = ch.id AND m2.user_id = ?)
        """,
        (user_id, user_id, user_id),
    ).fetchall()
    return sum(r["unread"] for r in rows)


def _can_access_channel(conn, channel_row, user_id: int) -> bool:
    if channel_row["type"] in ("public", "sport"):
        return True
    member = conn.execute(
        "SELECT 1 FROM chat_members WHERE channel_id = ? AND user_id = ?",
        (channel_row["id"], user_id),
    ).fetchone()
    return member is not None


def handle_list_channels(conn, _query, _body, token):
    viewer = _require_user(conn, token)
    uid = viewer["id"]
    rows = conn.execute(
        """
        SELECT ch.*,
               COALESCE(cm.last_read_id, 0) AS last_read_id,
               (SELECT m.body FROM chat_messages m WHERE m.channel_id = ch.id ORDER BY m.id DESC LIMIT 1) AS last_body,
               (SELECT m.created_at FROM chat_messages m WHERE m.channel_id = ch.id ORDER BY m.id DESC LIMIT 1) AS last_at,
               (SELECT COUNT(*) FROM chat_messages m
                WHERE m.channel_id = ch.id AND m.id > COALESCE(cm.last_read_id, 0) AND m.sender_id != ?) AS unread_count
        FROM chat_channels ch
        LEFT JOIN chat_members cm ON cm.channel_id = ch.id AND cm.user_id = ?
        WHERE ch.type IN ('public', 'sport')
           OR EXISTS (SELECT 1 FROM chat_members m2 WHERE m2.channel_id = ch.id AND m2.user_id = ?)
        ORDER BY
            CASE ch.type WHEN 'public' THEN 0 WHEN 'sport' THEN 1 WHEN 'group' THEN 2 ELSE 3 END,
            ch.id ASC
        """,
        (uid, uid, uid),
    ).fetchall()

    channels = []
    for r in rows:
        name = r["name"]
        peer = None
        member_count = None
        if r["type"] == "dm":
            peer_row = conn.execute(
                """
                SELECT u.id, u.full_name, u.hostel, u.batch, u.branch, u.avatar_color
                FROM chat_members cm
                JOIN users u ON u.id = cm.user_id
                WHERE cm.channel_id = ? AND cm.user_id != ?
                LIMIT 1
                """,
                (r["id"], uid),
            ).fetchone()
            if peer_row:
                name = peer_row["full_name"]
                peer = {
                    "id": peer_row["id"],
                    "full_name": peer_row["full_name"],
                    "initials": initials_for_name(peer_row["full_name"]),
                    "hostel": peer_row["hostel"],
                    "batch": peer_row["batch"],
                    "branch": peer_row["branch"],
                    "avatar_color": peer_row["avatar_color"],
                }
        elif r["type"] == "group":
            member_count = conn.execute(
                "SELECT COUNT(*) AS c FROM chat_members WHERE channel_id = ?",
                (r["id"],),
            ).fetchone()["c"]

        channels.append(
            {
                "id": r["id"],
                "slug": r["slug"],
                "type": r["type"],
                "name": name,
                "description": r["description"],
                "sport": r["sport"],
                "last_message": r["last_body"] or "",
                "last_at": r["last_at"],
                "unread_count": r["unread_count"],
                "peer": peer,
                "member_count": member_count,
            }
        )
    return {"channels": channels}


def handle_get_messages(conn, channel_id_str: str, query, token):
    viewer = _require_user(conn, token)
    try:
        channel_id = int(channel_id_str)
    except ValueError:
        raise APIError("Invalid channel ID.", status=400)
    channel = conn.execute("SELECT * FROM chat_channels WHERE id = ?", (channel_id,)).fetchone()
    if not channel:
        raise APIError("Channel not found.", status=404)
    if not _can_access_channel(conn, channel, viewer["id"]):
        raise APIError("You do not have access to this private chat.", status=403)

    try:
        after_id = int(query.get("after_id", 0))
    except ValueError:
        after_id = 0

    rows = conn.execute(
        """
        SELECT m.id, m.channel_id, m.sender_id, m.body, m.created_at,
               u.full_name, u.hostel, u.batch, u.branch, u.avatar_color
        FROM chat_messages m
        JOIN users u ON u.id = m.sender_id
        WHERE m.channel_id = ? AND m.id > ?
        ORDER BY m.id ASC
        LIMIT 120
        """,
        (channel_id, after_id),
    ).fetchall()

    members = []
    if channel["type"] in ("group", "dm"):
        m_rows = conn.execute(
            """
            SELECT u.id, u.full_name, u.hostel, u.batch, u.branch, u.avatar_color
            FROM chat_members cm
            JOIN users u ON u.id = cm.user_id
            WHERE cm.channel_id = ?
            ORDER BY u.full_name
            """,
            (channel_id,),
        ).fetchall()
        members = [
            {
                "id": m["id"],
                "full_name": m["full_name"],
                "initials": initials_for_name(m["full_name"]),
                "hostel": m["hostel"],
                "avatar_color": m["avatar_color"],
            }
            for m in m_rows
        ]

    # Mark read up to latest message
    latest_row = conn.execute(
        "SELECT COALESCE(MAX(id), 0) AS max_id FROM chat_messages WHERE channel_id = ?",
        (channel_id,),
    ).fetchone()
    _ensure_membership(conn, channel_id, viewer["id"])
    conn.execute(
        "UPDATE chat_members SET last_read_id = MAX(last_read_id, ?) WHERE channel_id = ? AND user_id = ?",
        (latest_row["max_id"], channel_id, viewer["id"]),
    )
    conn.commit()

    return {
        "channel": {
            "id": channel["id"],
            "type": channel["type"],
            "name": channel["name"],
            "description": channel["description"],
            "sport": channel["sport"],
            "members": members,
        },
        "messages": [
            {
                "id": r["id"],
                "channel_id": r["channel_id"],
                "sender_id": r["sender_id"],
                "sender_name": r["full_name"],
                "sender_initials": initials_for_name(r["full_name"]),
                "sender_hostel": r["hostel"],
                "sender_batch": r["batch"],
                "sender_color": r["avatar_color"],
                "is_self": r["sender_id"] == viewer["id"],
                "body": r["body"],
                "created_at": r["created_at"],
            }
            for r in rows
        ],
    }


def handle_post_message(conn, channel_id_str: str, body, token):
    viewer = _require_user(conn, token)
    try:
        channel_id = int(channel_id_str)
    except ValueError:
        raise APIError("Invalid channel ID.", status=400)
    channel = conn.execute("SELECT * FROM chat_channels WHERE id = ?", (channel_id,)).fetchone()
    if not channel:
        raise APIError("Channel not found.", status=404)
    if not _can_access_channel(conn, channel, viewer["id"]):
        raise APIError("You cannot post in this private chat.", status=403)

    text = clamp_text(body.get("body", ""), 1000)
    if not text:
        raise APIError("Message cannot be empty.", status=400)

    now = utc_now_iso()
    cur = conn.execute(
        "INSERT INTO chat_messages(channel_id, sender_id, body, created_at) VALUES (?, ?, ?, ?)",
        (channel_id, viewer["id"], text, now),
    )
    msg_id = cur.lastrowid
    _ensure_membership(conn, channel_id, viewer["id"])
    conn.execute(
        "UPDATE chat_members SET last_read_id = ? WHERE channel_id = ? AND user_id = ?",
        (msg_id, channel_id, viewer["id"]),
    )
    conn.commit()
    return {
        "message": {
            "id": msg_id,
            "channel_id": channel_id,
            "sender_id": viewer["id"],
            "sender_name": viewer["full_name"],
            "sender_initials": initials_for_name(viewer["full_name"]),
            "sender_hostel": viewer["hostel"],
            "sender_batch": viewer["batch"],
            "sender_color": viewer["avatar_color"],
            "is_self": True,
            "body": text,
            "created_at": now,
        }
    }, 201


def handle_create_group_chat(conn, _query, body, token):
    viewer = _require_user(conn, token)
    name = clamp_text(body.get("name", ""), 60)
    description = clamp_text(body.get("description", ""), 180)
    raw_members = body.get("member_ids", [])
    if not name or len(name) < 2:
        raise APIError("Please provide a group name (at least 2 characters).", status=400)
    if not isinstance(raw_members, list):
        raise APIError("member_ids must be a list.", status=400)

    member_ids = {viewer["id"]}
    for item in raw_members:
        try:
            uid = int(item)
            if conn.execute("SELECT 1 FROM users WHERE id = ?", (uid,)).fetchone():
                member_ids.add(uid)
        except (TypeError, ValueError):
            continue

    now = utc_now_iso()
    cur = conn.execute(
        """
        INSERT INTO chat_channels(type, name, description, created_by, created_at)
        VALUES ('group', ?, ?, ?, ?)
        """,
        (name, description or "Private match coordination group.", viewer["id"], now),
    )
    channel_id = cur.lastrowid
    for uid in member_ids:
        conn.execute(
            "INSERT OR IGNORE INTO chat_members(channel_id, user_id, last_read_id, joined_at) VALUES (?, ?, 0, ?)",
            (channel_id, uid, now),
        )
    welcome_msg = clamp_text(
        body.get("initial_message", f"{viewer['full_name']} created group \"{name}\"."),
        400,
    )
    conn.execute(
        "INSERT INTO chat_messages(channel_id, sender_id, body, created_at) VALUES (?, ?, ?, ?)",
        (channel_id, viewer["id"], welcome_msg, now),
    )
    conn.commit()
    return {"id": channel_id, "name": name}, 201


def handle_start_dm(conn, _query, body, token):
    viewer = _require_user(conn, token)
    try:
        peer_id = int(body.get("peer_user_id"))
    except (TypeError, ValueError):
        raise APIError("Invalid student ID.", status=400)
    if peer_id == viewer["id"]:
        raise APIError("Cannot start a direct message with yourself.", status=400)
    peer = conn.execute("SELECT * FROM users WHERE id = ?", (peer_id,)).fetchone()
    if not peer:
        raise APIError("Student not found.", status=404)

    dm_key = make_dm_key(viewer["id"], peer_id)
    existing = conn.execute("SELECT id FROM chat_channels WHERE dm_key = ?", (dm_key,)).fetchone()
    if existing:
        return {"id": existing["id"], "peer_name": peer["full_name"]}

    now = utc_now_iso()
    cur = conn.execute(
        "INSERT INTO chat_channels(type, name, description, dm_key, created_by, created_at) VALUES ('dm', 'Direct Message', '', ?, ?, ?)",
        (dm_key, viewer["id"], now),
    )
    channel_id = cur.lastrowid
    for uid in (viewer["id"], peer_id):
        conn.execute(
            "INSERT OR IGNORE INTO chat_members(channel_id, user_id, last_read_id, joined_at) VALUES (?, ?, 0, ?)",
            (channel_id, uid, now),
        )
    conn.commit()
    return {"id": channel_id, "peer_name": peer["full_name"]}, 201


# ---------------------------------------------------------------------------
# Broken Equipment & Facility Complaints
# ---------------------------------------------------------------------------

def handle_list_complaints(conn, query, _body, token):
    viewer = _require_user(conn, token)
    status = clamp_text(query.get("status", ""), 30)
    severity = clamp_text(query.get("severity", ""), 30)
    sport = clamp_text(query.get("sport", ""), 40)
    court_id = clamp_text(query.get("court_id", ""), 16)

    where, params = [], []
    if status in COMPLAINT_STATUSES:
        where.append("comp.status = ?")
        params.append(status)
    if severity in COMPLAINT_SEVERITIES:
        where.append("comp.severity = ?")
        params.append(severity)
    if sport:
        where.append("comp.sport = ?")
        params.append(sport)
    if court_id:
        try:
            where.append("comp.court_id = ?")
            params.append(int(court_id))
        except ValueError:
            pass

    sql = """
        SELECT comp.*,
               c.name AS court_name, c.venue_group, c.short_name,
               u.full_name AS reporter_name, u.hostel AS reporter_hostel,
               u.avatar_color AS reporter_color,
               u2.full_name AS updated_by_name,
               (SELECT COUNT(*) FROM complaint_upvotes cu WHERE cu.complaint_id = comp.id) AS upvotes,
               (SELECT COUNT(*) FROM complaint_upvotes cu WHERE cu.complaint_id = comp.id AND cu.user_id = ?) AS user_upvoted
        FROM complaints comp
        JOIN courts c ON c.id = comp.court_id
        JOIN users u ON u.id = comp.reporter_id
        LEFT JOIN users u2 ON u2.id = comp.updated_by
    """
    all_params: List = [viewer["id"]]
    if where:
        sql += " WHERE " + " AND ".join(where)
        all_params.extend(params)
    sql += """
        ORDER BY
            CASE comp.status WHEN 'Open' THEN 0 WHEN 'In Review' THEN 1 ELSE 2 END,
            CASE comp.severity WHEN 'Critical' THEN 0 WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
            comp.created_at DESC
    """
    rows = conn.execute(sql, tuple(all_params)).fetchall()

    return {
        "complaints": [
            {
                "id": r["id"],
                "court_id": r["court_id"],
                "court_name": r["court_name"],
                "venue_group": r["venue_group"],
                "sport": r["sport"],
                "category": r["category"],
                "severity": r["severity"],
                "title": r["title"],
                "description": r["description"],
                "photo_url": r["photo_url"],
                "status": r["status"],
                "resolution_note": r["resolution_note"] or "",
                "reporter_id": r["reporter_id"],
                "reporter_name": r["reporter_name"],
                "reporter_initials": initials_for_name(r["reporter_name"]),
                "reporter_hostel": r["reporter_hostel"],
                "reporter_color": r["reporter_color"],
                "updated_by_name": r["updated_by_name"],
                "upvotes": r["upvotes"],
                "user_upvoted": bool(r["user_upvoted"]),
                "created_at": r["created_at"],
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]
    }


def handle_create_complaint(conn, _query, body, token):
    viewer = _require_user(conn, token)
    try:
        court_id = int(body.get("court_id"))
    except (TypeError, ValueError):
        raise APIError("Please select a specific venue/court.", status=400)
    court = conn.execute("SELECT * FROM courts WHERE id = ?", (court_id,)).fetchone()
    if not court:
        raise APIError("Selected court does not exist.", status=404)

    title = clamp_text(body.get("title", ""), 120)
    description = clamp_text(body.get("description", ""), 800)
    category = clamp_text(body.get("category", "Equipment / Table"), 40)
    severity = clamp_text(body.get("severity", "Medium"), 20)
    if severity not in COMPLAINT_SEVERITIES:
        raise APIError("Invalid severity level.", status=400)
    if category not in COMPLAINT_CATEGORIES:
        category = "Other"
    if not title or len(title) < 4:
        raise APIError("Please enter a short issue title (at least 4 characters).", status=400)
    if not description or len(description) < 8:
        raise APIError("Please describe the broken equipment or facility issue.", status=400)

    photo_raw = body.get("photo_data", "") or ""
    try:
        photo_url = save_data_uri_image(photo_raw, UPLOADS_DIR) if photo_raw else ""
    except ValueError as exc:
        raise APIError(str(exc), status=400)

    now = utc_now_iso()
    cur = conn.execute(
        """
        INSERT INTO complaints(
            court_id, sport, reporter_id, category, severity, title,
            description, photo_url, status, resolution_note, updated_by,
            created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Open', '', ?, ?, ?)
        """,
        (
            court_id,
            court["sport"],
            viewer["id"],
            category,
            severity,
            title,
            description,
            photo_url,
            viewer["id"],
            now,
            now,
        ),
    )
    comp_id = cur.lastrowid
    conn.execute(
        "INSERT OR IGNORE INTO complaint_upvotes(complaint_id, user_id, created_at) VALUES (?, ?, ?)",
        (comp_id, viewer["id"], now),
    )
    conn.commit()
    return {"id": comp_id, "photo_url": photo_url, "ok": True}, 201


def handle_update_complaint(conn, complaint_id_str: str, body, token):
    viewer = _require_user(conn, token)
    try:
        comp_id = int(complaint_id_str)
    except ValueError:
        raise APIError("Invalid complaint ID.", status=400)
    comp = conn.execute("SELECT * FROM complaints WHERE id = ?", (comp_id,)).fetchone()
    if not comp:
        raise APIError("Complaint not found.", status=404)

    status = clamp_text(body.get("status", comp["status"]), 30)
    if status not in COMPLAINT_STATUSES:
        raise APIError("Invalid status.", status=400)
    res_note = clamp_text(body.get("resolution_note", comp["resolution_note"]), 400)

    conn.execute(
        """
        UPDATE complaints
        SET status = ?, resolution_note = ?, updated_by = ?, updated_at = ?
        WHERE id = ?
        """,
        (status, res_note, viewer["id"], utc_now_iso(), comp_id),
    )
    conn.commit()
    return {"ok": True, "status": status, "resolution_note": res_note}


def handle_upvote_complaint(conn, complaint_id_str: str, token):
    viewer = _require_user(conn, token)
    try:
        comp_id = int(complaint_id_str)
    except ValueError:
        raise APIError("Invalid complaint ID.", status=400)
    existing = conn.execute(
        "SELECT 1 FROM complaint_upvotes WHERE complaint_id = ? AND user_id = ?",
        (comp_id, viewer["id"]),
    ).fetchone()
    if existing:
        conn.execute(
            "DELETE FROM complaint_upvotes WHERE complaint_id = ? AND user_id = ?",
            (comp_id, viewer["id"]),
        )
        upvoted = False
    else:
        conn.execute(
            "INSERT INTO complaint_upvotes(complaint_id, user_id, created_at) VALUES (?, ?, ?)",
            (comp_id, viewer["id"], utc_now_iso()),
        )
        upvoted = True
    conn.commit()
    count = conn.execute(
        "SELECT COUNT(*) AS c FROM complaint_upvotes WHERE complaint_id = ?",
        (comp_id,),
    ).fetchone()["c"]
    return {"upvoted": upvoted, "upvotes": count}
