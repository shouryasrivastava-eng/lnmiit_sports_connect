"""Idempotent seed script for LNMIIT SportsConnect.

Run standalone with:
    python3 -m backend.seed
"""

from datetime import datetime, timedelta, timezone
from backend.auth import hash_password
from backend.config import DB_PATH, PUBLIC_CHANNELS, VENUES_SEED
from backend.db import get_connection, init_db
from backend.utils import make_dm_key


SAMPLE_STUDENTS = [
    {
        "email": "aarav.sharma@lnmiit.ac.in",
        "full_name": "Aarav Sharma",
        "roll_number": "23UCS042",
        "bio": "Badminton doubles regular and B-Wing TT defender. Down for evening matches or late-night rallies.",
        "batch": "Y23",
        "branch": "CSE",
        "hostel": "Hostel B Wing",
        "preferred_time": "Evening",
        "avatar_color": "#0d9488",
        "sports": [
            ("Badminton", "Advanced"),
            ("Table Tennis", "Intermediate"),
            ("Squash", "Beginner"),
        ],
    },
    {
        "email": "diya.mehta@lnmiit.ac.in",
        "full_name": "Diya Mehta",
        "roll_number": "23UCC108",
        "bio": "Varsity badminton squad member & casual tennis player. Always looking for competitive hitting partners.",
        "batch": "Y23",
        "branch": "CCE",
        "hostel": "GH-1",
        "preferred_time": "Morning",
        "avatar_color": "#4f46e5",
        "sports": [
            ("Badminton", "Varsity/Competitive"),
            ("Tennis", "Intermediate"),
            ("Volleyball", "Intermediate"),
        ],
    },
    {
        "email": "kabir.verma@lnmiit.ac.in",
        "full_name": "Kabir Verma",
        "roll_number": "24UCS155",
        "bio": "Basketball point guard and hostel wing organizer. Let's run 5v5 full court after labs!",
        "batch": "Y24",
        "branch": "CSE",
        "hostel": "Hostel B Wing",
        "preferred_time": "Evening",
        "avatar_color": "#ea580c",
        "sports": [
            ("Basketball", "Advanced"),
            ("Table Tennis", "Advanced"),
            ("Football", "Intermediate"),
        ],
    },
    {
        "email": "rohan.patel@lnmiit.ac.in",
        "full_name": "Rohan Patel",
        "roll_number": "22UEC087",
        "bio": "Captain material on the football pitch and weekend cricket opener. Friendly to all skill levels.",
        "batch": "Y22",
        "branch": "ECE",
        "hostel": "BH-3",
        "preferred_time": "Morning",
        "avatar_color": "#0284c7",
        "sports": [
            ("Football", "Varsity/Competitive"),
            ("Cricket", "Advanced"),
            ("Badminton", "Intermediate"),
        ],
    },
    {
        "email": "ananya.gupta@lnmiit.ac.in",
        "full_name": "Ananya Gupta",
        "roll_number": "24UDS029",
        "bio": "Just started learning squash and table tennis. Super eager to play fun beginner-friendly rallies!",
        "batch": "Y24",
        "branch": "DSAI",
        "hostel": "GH-1",
        "preferred_time": "Evening",
        "avatar_color": "#db2777",
        "sports": [
            ("Squash", "Beginner"),
            ("Table Tennis", "Beginner"),
            ("Badminton", "Intermediate"),
        ],
    },
    {
        "email": "vikram.joshi@lnmiit.ac.in",
        "full_name": "Vikram Joshi",
        "roll_number": "23UME061",
        "bio": "Volleyball setter & cricket wicketkeeper. Usually on Court 1 around 6 PM daily.",
        "batch": "Y23",
        "branch": "ME",
        "hostel": "BH-2",
        "preferred_time": "Evening",
        "avatar_color": "#059669",
        "sports": [
            ("Volleyball", "Varsity/Competitive"),
            ("Cricket", "Intermediate"),
            ("Basketball", "Intermediate"),
        ],
    },
    {
        "email": "sneha.iyer@lnmiit.ac.in",
        "full_name": "Sneha Iyer",
        "roll_number": "25UCS014",
        "bio": "Y25 fresher looking for tennis & basketball crews on campus. Say hi on Public Lounge!",
        "batch": "Y25",
        "branch": "CSE",
        "hostel": "GH-1",
        "preferred_time": "Late Night",
        "avatar_color": "#7c3aed",
        "sports": [
            ("Tennis", "Advanced"),
            ("Basketball", "Beginner"),
            ("Badminton", "Intermediate"),
        ],
    },
    {
        "email": "devansh.malhotra@lnmiit.ac.in",
        "full_name": "Devansh Malhotra",
        "roll_number": "23UCS201",
        "bio": "Hostel B Wing TT table regular. Bringing spare 3-star balls every night at 10 PM.",
        "batch": "Y23",
        "branch": "CSE",
        "hostel": "Hostel B Wing",
        "preferred_time": "Late Night",
        "avatar_color": "#ca8a04",
        "sports": [
            ("Table Tennis", "Varsity/Competitive"),
            ("Badminton", "Intermediate"),
            ("Cricket", "Beginner"),
        ],
    },
]


def _iso_offset(minutes_ago: int = 0) -> str:
    return (
        datetime.now(timezone.utc).replace(microsecond=0)
        - timedelta(minutes=minutes_ago)
    ).isoformat()


def seed_database(db_path=DB_PATH, force_demo_data: bool = False) -> dict:
    init_db(db_path)
    conn = get_connection(db_path)
    summary = {"courts": 0, "channels": 0, "users": 0, "seeded_demo": False}
    try:
        # 1. Seed exact LNMIIT venues/courts (idempotent upsert)
        for v in VENUES_SEED:
            conn.execute(
                """
                INSERT INTO courts(slug, sport, venue_group, name, short_name, capacity, surface_note)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(slug) DO UPDATE SET
                    sport = excluded.sport,
                    venue_group = excluded.venue_group,
                    name = excluded.name,
                    short_name = excluded.short_name,
                    capacity = excluded.capacity,
                    surface_note = excluded.surface_note
                """,
                (
                    v["slug"],
                    v["sport"],
                    v["venue_group"],
                    v["name"],
                    v["short_name"],
                    v["capacity"],
                    v["surface_note"],
                ),
            )
            summary["courts"] += 1

        # 2. Seed public & per-sport channels (idempotent)
        now = _iso_offset(180)
        for ch in PUBLIC_CHANNELS:
            conn.execute(
                """
                INSERT OR IGNORE INTO chat_channels(slug, type, name, description, sport, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (ch["slug"], ch["type"], ch["name"], ch["description"], ch["sport"], now),
            )
            summary["channels"] += 1

        # 3. Seed demo students only if users table is empty (or force_demo_data=True)
        existing_users = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        if existing_users > 0 and not force_demo_data:
            conn.commit()
            return summary

        pw_hash, pw_salt = hash_password("demo1234")
        user_ids = {}
        for idx, student in enumerate(SAMPLE_STUDENTS):
            conn.execute(
                """
                INSERT OR IGNORE INTO users(
                    email, password_hash, password_salt, full_name, roll_number,
                    bio, batch, branch, hostel, preferred_time, avatar_color,
                    is_onboarded, is_demo, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 1, ?)
                """,
                (
                    student["email"],
                    pw_hash,
                    pw_salt,
                    student["full_name"],
                    student["roll_number"],
                    student["bio"],
                    student["batch"],
                    student["branch"],
                    student["hostel"],
                    student["preferred_time"],
                    student["avatar_color"],
                    _iso_offset(300 - idx * 20),
                ),
            )
            row = conn.execute(
                "SELECT id FROM users WHERE email = ?", (student["email"],)
            ).fetchone()
            uid = row["id"]
            user_ids[student["email"]] = uid
            summary["users"] += 1
            for sport, level in student["sports"]:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO user_sports(user_id, sport, skill_level)
                    VALUES (?, ?, ?)
                    """,
                    (uid, sport, level),
                )

        # Helper lookups
        court_rows = conn.execute("SELECT id, slug, sport FROM courts").fetchall()
        courts = {r["slug"]: r["id"] for r in court_rows}
        aarav = user_ids["aarav.sharma@lnmiit.ac.in"]
        diya = user_ids["diya.mehta@lnmiit.ac.in"]
        kabir = user_ids["kabir.verma@lnmiit.ac.in"]
        rohan = user_ids["rohan.patel@lnmiit.ac.in"]
        ananya = user_ids["ananya.gupta@lnmiit.ac.in"]
        vikram = user_ids["vikram.joshi@lnmiit.ac.in"]
        sneha = user_ids["sneha.iyer@lnmiit.ac.in"]
        devansh = user_ids["devansh.malhotra@lnmiit.ac.in"]

        # 4. Seed friendships & pending requests
        friend_pairs = [
            (aarav, diya, "accepted"),
            (aarav, kabir, "accepted"),
            (aarav, devansh, "accepted"),
            (diya, ananya, "accepted"),
            (kabir, vikram, "accepted"),
            (rohan, aarav, "pending"),   # incoming for Aarav
            (sneha, aarav, "pending"),   # incoming for Aarav
            (aarav, vikram, "pending"),  # outgoing from Aarav
        ]
        for s_id, r_id, status in friend_pairs:
            conn.execute(
                """
                INSERT OR IGNORE INTO friend_requests(sender_id, receiver_id, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (s_id, r_id, status, _iso_offset(90), _iso_offset(60)),
            )

        # 5. Seed today's & tomorrow's Willing-to-Play + Open Lobbies
        today = datetime.now().strftime("%Y-%m-%d")
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")

        interests = [
            (courts["badminton-main-1"], today, "18:00-19:00", aarav, "Advanced", "Bringing Yonex Mavis 350 shuttles!"),
            (courts["badminton-main-1"], today, "18:00-19:00", diya, "Varsity/Competitive", "Warmup + doubles games"),
            (courts["badminton-main-1"], today, "18:00-19:00", devansh, "Intermediate", "Happy to rotate in"),
            (courts["badminton-main-2"], today, "19:00-20:00", ananya, "Intermediate", "Casual rallies welcome"),
            (courts["basketball-main-1"], today, "18:00-19:00", kabir, "Advanced", "Need 4 more for full court 5v5"),
            (courts["basketball-main-1"], today, "18:00-19:00", vikram, "Intermediate", "In for half/full court"),
            (courts["basketball-main-1"], today, "18:00-19:00", sneha, "Beginner", "Joining if chill vibes"),
            (courts["football-main-1"], today, "06:00-07:00", rohan, "Varsity/Competitive", "Morning passing + 7v7"),
            (courts["football-main-1"], today, "06:00-07:00", kabir, "Intermediate", "Bringing bibs"),
            (courts["tennis-main-1"], today, "17:00-18:00", sneha, "Advanced", "Looking for singles hitting partner"),
            (courts["squash-main-1"], today, "20:00-21:00", aarav, "Beginner", "First time trying glass court"),
            (courts["squash-main-1"], today, "20:00-21:00", ananya, "Beginner", "Let's learn together!"),
            (courts["volleyball-main-1"], today, "18:00-19:00", vikram, "Varsity/Competitive", "Setting practice & 6v6"),
            (courts["hostel-b-badminton-1"], today, "22:00-22:45", aarav, "Advanced", "Closing 45-min wing showdown!"),
            (courts["hostel-b-badminton-1"], today, "22:00-22:45", kabir, "Intermediate", "Down for quick 2 sets"),
            (courts["hostel-b-tt-2"], today, "21:00-22:00", devansh, "Varsity/Competitive", "Best of 5 knockout"),
            (courts["hostel-b-tt-2"], today, "21:00-22:00", aarav, "Intermediate", "Count me in!"),
            (courts["cricket-main-1"], tomorrow, "07:00-08:00", rohan, "Advanced", "Morning net session & knocks"),
            (courts["cricket-main-1"], tomorrow, "07:00-08:00", vikram, "Intermediate", "Bringing wicketkeeping gloves"),
        ]
        for c_id, s_date, s_key, u_id, skill, note in interests:
            conn.execute(
                """
                INSERT OR IGNORE INTO slot_interest(court_id, slot_date, slot_key, user_id, skill_level, note, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'willing', ?)
                """,
                (c_id, s_date, s_key, u_id, skill, note, _iso_offset(45)),
            )

        # Open Lobbies (prevent double-booking via UNIQUE constraint)
        lobbies = [
            (
                courts["badminton-main-1"],
                today,
                "18:00-19:00",
                aarav,
                "Evening Doubles Mixer",
                "Intermediate",
                4,
                0,
                "Fast-paced doubles rotation on Court 1. 1 spot open!",
                "open",
                [aarav, diya, devansh],
            ),
            (
                courts["basketball-main-1"],
                today,
                "18:00-19:00",
                kabir,
                "Full Court 5v5 Run",
                "Any",
                10,
                0,
                "Bring light/dark tee for teams. First to 21 wins.",
                "open",
                [kabir, vikram, sneha],
            ),
            (
                courts["squash-main-1"],
                today,
                "20:00-21:00",
                ananya,
                "Beginner Squash Intro",
                "Beginner",
                2,
                1,
                "Full 1v1 booked! Waitlist open in case someone cancels.",
                "full",
                [ananya, aarav],
            ),
            (
                courts["hostel-b-badminton-1"],
                today,
                "22:00-22:45",
                kabir,
                "B-Wing Closing Slot Match",
                "Any",
                4,
                0,
                "Last 45 minutes before curfew lights off. Open to B Wing & guests.",
                "open",
                [kabir, aarav],
            ),
            (
                courts["football-main-1"],
                tomorrow,
                "06:00-07:00",
                rohan,
                "Morning 7v7 Friendly",
                "Intermediate",
                14,
                0,
                "Sunrise kickoff at Main Field. Bring studs & water.",
                "open",
                [rohan, kabir, vikram],
            ),
        ]
        for c_id, s_date, s_key, host_id, title, skill, max_p, excl, notes, status, members in lobbies:
            conn.execute(
                """
                INSERT OR IGNORE INTO lobbies(
                    court_id, slot_date, slot_key, host_id, title, skill_level,
                    max_players, is_exclusive_booking, notes, status, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (c_id, s_date, s_key, host_id, title, skill, max_p, excl, notes, status, _iso_offset(40)),
            )
            l_row = conn.execute(
                "SELECT id FROM lobbies WHERE court_id = ? AND slot_date = ? AND slot_key = ?",
                (c_id, s_date, s_key),
            ).fetchone()
            if l_row:
                for m_uid in members:
                    role = "host" if m_uid == host_id else "player"
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO lobby_members(lobby_id, user_id, role, joined_at)
                        VALUES (?, ?, ?, ?)
                        """,
                        (l_row["id"], m_uid, role, _iso_offset(35)),
                    )

        # 6. Seed Public, Sport, Private Group, and DM chat messages
        def ch_id(slug):
            return conn.execute(
                "SELECT id FROM chat_channels WHERE slug = ?", (slug,)
            ).fetchone()["id"]

        seeded_msgs = [
            (ch_id("general-lounge"), rohan, "Welcome to LNMIIT SportsConnect! Drop your evening plans here.", 110),
            (ch_id("general-lounge"), diya, "Anyone up for Badminton Court 1 at 6 PM? Need one more for doubles!", 65),
            (ch_id("general-lounge"), kabir, "Basketball 5v5 lobby is live for 18:00–19:00. All batches welcome!", 32),
            (ch_id("general-lounge"), devansh, "Heads up: Hostel B Wing TT Table 1 net clamp is loose, use Table 2 tonight.", 14),
            (ch_id("badminton"), aarav, "Court 1 is free right now for 6 PM doubles mixer — join the lobby!", 48),
            (ch_id("badminton"), diya, "Count me in! I'll bring extra grip tape too.", 30),
            (ch_id("basketball"), kabir, "Court 1 lights were bright yesterday. Let's get a full run tonight.", 55),
            (ch_id("football"), rohan, "Morning 7v7 tomorrow at 6:00 AM sharp! Wearing bibs.", 70),
            (ch_id("hostel-b-wing"), devansh, "22:00–22:45 closing slot at B-Wing Badminton Court is open. Join up!", 20),
            (ch_id("hostel-b-wing"), aarav, "On it! Bringing fresh shuttles from my room.", 12),
        ]
        for c_id, u_id, body, mins in seeded_msgs:
            conn.execute(
                "INSERT INTO chat_messages(channel_id, sender_id, body, created_at) VALUES (?, ?, ?, ?)",
                (c_id, u_id, body, _iso_offset(mins)),
            )

        # Private Group Chat: "B-Wing Night Squad"
        conn.execute(
            """
            INSERT OR IGNORE INTO chat_channels(slug, type, name, description, created_by, created_at)
            VALUES (?, 'group', ?, ?, ?, ?)
            """,
            (
                "grp-bwing-night-squad",
                "B-Wing Night Squad",
                "Private group for Hostel B Wing late-night badminton & TT games.",
                aarav,
                _iso_offset(80),
            ),
        )
        grp_id = conn.execute(
            "SELECT id FROM chat_channels WHERE slug = ?", ("grp-bwing-night-squad",)
        ).fetchone()["id"]
        for m_uid in (aarav, kabir, devansh):
            conn.execute(
                "INSERT OR IGNORE INTO chat_members(channel_id, user_id, last_read_id, joined_at) VALUES (?, ?, 0, ?)",
                (grp_id, m_uid, _iso_offset(80)),
            )
        conn.execute(
            "INSERT INTO chat_messages(channel_id, sender_id, body, created_at) VALUES (?, ?, ?, ?)",
            (grp_id, kabir, "Who's down for the 10:00–10:45 PM closing slot tonight?", _iso_offset(24)),
        )
        conn.execute(
            "INSERT INTO chat_messages(channel_id, sender_id, body, created_at) VALUES (?, ?, ?, ?)",
            (grp_id, aarav, "Me! Already joined the lobby on B-Wing Court.", _iso_offset(18)),
        )

        # Direct Message thread: Aarav <-> Diya
        dm_k = make_dm_key(aarav, diya)
        conn.execute(
            """
            INSERT OR IGNORE INTO chat_channels(type, name, description, dm_key, created_by, created_at)
            VALUES ('dm', 'Direct Message', '', ?, ?, ?)
            """,
            (dm_k, aarav, _iso_offset(60)),
        )
        dm_id = conn.execute(
            "SELECT id FROM chat_channels WHERE dm_key = ?", (dm_k,)
        ).fetchone()["id"]
        for m_uid in (aarav, diya):
            conn.execute(
                "INSERT OR IGNORE INTO chat_members(channel_id, user_id, last_read_id, joined_at) VALUES (?, ?, 0, ?)",
                (dm_id, m_uid, _iso_offset(60)),
            )
        conn.execute(
            "INSERT INTO chat_messages(channel_id, sender_id, body, created_at) VALUES (?, ?, ?, ?)",
            (dm_id, diya, "Hey Aarav, should we do mixed doubles warmup at 5:50 PM?", _iso_offset(22)),
        )
        conn.execute(
            "INSERT INTO chat_messages(channel_id, sender_id, body, created_at) VALUES (?, ?, ?, ?)",
            (dm_id, aarav, "Sounds awesome! Meet near Court 1 entrance.", _iso_offset(15)),
        )

        # 7. Seed Broken Equipment & Facility Complaints
        complaints = [
            (
                courts["hostel-b-tt-1"],
                "Table Tennis",
                devansh,
                "Equipment / Table",
                "High",
                "Broken net clamp on Hostel B Wing TT Table 1",
                "Left side screw clamp snapped off during last night's match, so the net sags ~4 cm in the center. Please use Table 2 until replaced.",
                "sample:tt-net",
                "Open",
                "",
                None,
                190,
                190,
            ),
            (
                courts["badminton-main-2"],
                "Badminton",
                diya,
                "Lighting",
                "Medium",
                "Flickering overhead LED above backhand corner",
                "The second LED fixture from the north wall flickers every few minutes during evening slots, distracting clears and smashes.",
                "sample:badminton-light",
                "In Review",
                "Maintenance electrician scheduled to inspect fixture tomorrow morning.",
                rohan,
                420,
                95,
            ),
            (
                courts["basketball-main-2"],
                "Basketball",
                kabir,
                "Rim / Backboard",
                "Critical",
                "Bent west hoop rim and torn net",
                "West-side rim is visibly tilted downward after heavy dunking; nylon net is completely shredded. Safety hazard for players underneath.",
                "sample:basketball-rim",
                "Open",
                "",
                None,
                310,
                310,
            ),
            (
                courts["tennis-main-1"],
                "Tennis",
                sneha,
                "Net / Mesh",
                "Low",
                "Center strap buckle replaced",
                "Center height strap was frayed and dragging last week. Sports committee replaced it with a fresh nylon strap.",
                "",
                "Resolved",
                "Verified regulation net height (0.914m at center).",
                vikram,
                960,
                140,
            ),
        ]
        for (
            c_id,
            sport,
            reporter,
            cat,
            sev,
            title,
            desc,
            photo,
            status,
            res_note,
            upd_by,
            c_ago,
            u_ago,
        ) in complaints:
            conn.execute(
                """
                INSERT INTO complaints(
                    court_id, sport, reporter_id, category, severity, title,
                    description, photo_url, status, resolution_note, updated_by,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    c_id,
                    sport,
                    reporter,
                    cat,
                    sev,
                    title,
                    desc,
                    photo,
                    status,
                    res_note,
                    upd_by,
                    _iso_offset(c_ago),
                    _iso_offset(u_ago),
                ),
            )
            comp_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            if status != "Resolved":
                conn.execute(
                    "INSERT OR IGNORE INTO complaint_upvotes(complaint_id, user_id, created_at) VALUES (?, ?, ?)",
                    (comp_id, aarav, _iso_offset(u_ago - 10)),
                )
                if sev in ("High", "Critical"):
                    conn.execute(
                        "INSERT OR IGNORE INTO complaint_upvotes(complaint_id, user_id, created_at) VALUES (?, ?, ?)",
                        (comp_id, kabir, _iso_offset(u_ago - 5)),
                    )

        conn.commit()
        summary["seeded_demo"] = True
        return summary
    finally:
        conn.close()


if __name__ == "__main__":
    result = seed_database(force_demo_data=True)
    print(f"Seeded LNMIIT SportsConnect database: {result}")
