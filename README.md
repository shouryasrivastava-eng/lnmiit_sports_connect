# LNMIIT SportsConnect

A full-stack campus sports matchmaking, court-booking, chat, and facility-issue web application tailored for **LNMIIT (The LNM Institute of Information Technology, Jaipur)**.

---

## Key Features

1. **Authentication & Student Profile (ID Creation)**
   - Register/Sign in with `@lnmiit.ac.in` email validation.
   - Built-in **Dev Mode toggle** on the Register form to allow non-`@lnmiit.ac.in` emails for testing.
   - PBKDF2-SHA256 salted password hashing and persistent SQLite sessions.
   - First-time **Onboarding & Profile Editor**: bio, roll number, batch (`Y22`–`Y25`, `M.Tech`, `PhD`), branch (`CSE`, `CCE`, `ECE`, `ME`, `DSAI`, `Other`), hostel/wing (`Hostel B Wing`, `BH-1`–`BH-4`, `GH-1`, `Day Scholar`), preferred time window, avatar accent, and per-sport skill levels (`Beginner`, `Intermediate`, `Advanced`, `Varsity/Competitive`).
   - **Friends System**: discover/filter students by sport, skill level, and hostel; send/cancel/accept/reject requests; remove friends; jump straight into Direct Messages.

2. **Exact Pre-Configured LNMIIT Sports Venues & Courts (17 total)**
   - **Badminton**: 3 courts (Main)
   - **Basketball**: 2 courts
   - **Volleyball**: 2 courts
   - **Tennis (Court Tennis)**: 1 court
   - **Squash**: 1 court
   - **Football**: 1 field
   - **Cricket**: 1 field
   - **Table Tennis**: 3 tables (Main)
   - **Hostel B Wing**: 1 Badminton court, 2 Table Tennis tables

3. **Time Slots & Willing-to-Play Matchmaking (6:00 AM – 10:45 PM)**
   - 16 full 1-hour slots (`06:00–07:00` through `21:00–22:00`)
   - Final closing slot `22:00–22:45` explicitly labeled **`45-min closing slot`**
   - Filter by Date, Sport, Venue Group (`Main Campus` / `Hostel B Wing`), specific Court/Table, Skill Level, and quick status chips (`All`, `With Players`, `My Slots`, `Open Only`, `Courts w/ Issues`).
   - Mark **Willing to Play** with skill level and note, **Create/Join/Leave Open Lobbies**, **automatic Waitlist** with promotion on leave, and **double-booking prevention** via SQLite `UNIQUE(court_id, slot_date, slot_key)`.
   - Displays friend badges on interested players and lobbies, plus one-click **Start Group Chat** from any lobby.

4. **Public Lounge, Per-Sport Channels, Private Group Chats & Friend DMs**
   - Near-real-time updates via lightweight incremental polling (`after_id`).
   - `#general-lounge` plus per-sport rooms (`#badminton`, `#basketball`, `#volleyball`, `#tennis`, `#squash`, `#football`, `#cricket`, `#table-tennis`, `#hostel-b-wing`).
   - Create **Private Group Chats** (access-controlled server-side so only members can view/post).
   - 1-on-1 **Direct Messages** with friends.

5. **Broken Equipment & Facility Complaint System**
   - **Report Issue** form tied to Sport, specific Venue/Court, Category, Severity (`Low`/`Medium`/`High`/`Critical`), real photo upload with live preview (saved under `data/uploads/`, max 2 MB), and notes.
   - Live **Complaints Board** with status workflow (`Open` → `In Review` → `Resolved`) and confirmation upvotes.
   - Active (`Open` / `In Review`) complaints **automatically surface warning badges** on affected court columns and slot cells across the schedule grid.

---

## Tech Stack Note

Node.js / npm is not installed on this machine (Python `3.9.6` and SQLite `3.54.0` are available natively), so this project uses a **zero-dependency full-stack architecture** that runs immediately out of the box with zero installs:
- **Backend**: Modular Python 3 REST API (`server.py` + `backend/`) with `sqlite3` persistence (`data/sportsconnect.db`).
- **Frontend**: Responsive modular ES-module SPA (`public/index.html`, `public/css/`, `public/js/components/`) styled with a clean design-token CSS system (zero CDN dependencies, instant offline load).

---

## Setup & Running Locally

```bash
cd /Users/abhi/.gemini/antigravity/scratch/lnmiit-sportsconnect

# Start the server (auto-creates & seeds data/sportsconnect.db on first launch)
python3 server.py
```

Open **http://127.0.0.1:8080** in your browser.

### Optional: Reset / Re-seed Database
```bash
python3 -m backend.seed
```

### Run Automated End-to-End Tests
```bash
python3 -m unittest discover -s tests -v
```

---

## Demo Student Accounts

All seeded accounts share the password **`demo1234`** (also available as one-click quick sign-in buttons on the login page):

| Name | Email | Hostel / Wing | Batch / Branch |
|---|---|---|---|
| Aarav Sharma | `aarav.sharma@lnmiit.ac.in` | Hostel B Wing | Y23 CSE |
| Diya Mehta | `diya.mehta@lnmiit.ac.in` | GH-1 | Y23 CCE |
| Kabir Verma | `kabir.verma@lnmiit.ac.in` | Hostel B Wing | Y24 CSE |
| Rohan Patel | `rohan.patel@lnmiit.ac.in` | BH-3 | Y22 ECE |
| Ananya Gupta | `ananya.gupta@lnmiit.ac.in` | GH-1 | Y24 DSAI |
| Vikram Joshi | `vikram.joshi@lnmiit.ac.in` | BH-2 | Y23 ME |
| Sneha Iyer | `sneha.iyer@lnmiit.ac.in` | GH-1 | Y25 CSE |
| Devansh Malhotra | `devansh.malhotra@lnmiit.ac.in` | Hostel B Wing | Y23 CSE |
