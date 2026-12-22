"""Application configuration, LNMIIT venues, and time slot definitions."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "sportsconnect.db"
PUBLIC_DIR = BASE_DIR / "public"

CAMPUS_EMAIL_DOMAIN = "lnmiit.ac.in"
DEFAULT_DEV_MODE_ALLOW_ANY_EMAIL = True

SKILL_LEVELS = [
    "Beginner",
    "Intermediate",
    "Advanced",
    "Varsity/Competitive",
]

BATCHES = ["Y22", "Y23", "Y24", "Y25", "M.Tech", "PhD"]
BRANCHES = ["CSE", "CCE", "ECE", "ME", "DSAI", "Other"]
HOSTELS = [
    "Hostel B Wing",
    "BH-1",
    "BH-2",
    "BH-3",
    "BH-4",
    "GH-1",
    "Day Scholar",
]

SPORTS = [
    "Badminton",
    "Basketball",
    "Volleyball",
    "Tennis",
    "Squash",
    "Football",
    "Cricket",
    "Table Tennis",
]

SPORT_DISPLAY_NAMES = {
    "Badminton": "Badminton",
    "Basketball": "Basketball",
    "Volleyball": "Volleyball",
    "Tennis": "Tennis (Court Tennis)",
    "Squash": "Squash",
    "Football": "Football",
    "Cricket": "Cricket",
    "Table Tennis": "Table Tennis",
}

COMPLAINT_SEVERITIES = ["Low", "Medium", "High", "Critical"]
COMPLAINT_STATUSES = ["Open", "In Review", "Resolved"]
COMPLAINT_CATEGORIES = [
    "Net / Mesh",
    "Rim / Backboard",
    "Lighting",
    "Court Surface / Turf",
    "Equipment / Table",
    "Seating / Fencing",
    "Water / Hygiene",
    "Other",
]

# Exact LNMIIT Sports Venues & Courts seed configuration (17 total courts/tables/fields)
VENUES_SEED = [
    # Badminton: 3 courts (Main)
    {
        "slug": "badminton-main-1",
        "sport": "Badminton",
        "venue_group": "Main Campus",
        "name": "Badminton Court 1 (Main)",
        "short_name": "Court 1",
        "capacity": 4,
        "surface_note": "Indoor wooden/synthetic mat, LED floodlights",
    },
    {
        "slug": "badminton-main-2",
        "sport": "Badminton",
        "venue_group": "Main Campus",
        "name": "Badminton Court 2 (Main)",
        "short_name": "Court 2",
        "capacity": 4,
        "surface_note": "Indoor synthetic mat, center court",
    },
    {
        "slug": "badminton-main-3",
        "sport": "Badminton",
        "venue_group": "Main Campus",
        "name": "Badminton Court 3 (Main)",
        "short_name": "Court 3",
        "capacity": 4,
        "surface_note": "Indoor synthetic mat, north side",
    },
    # Basketball: 2 courts
    {
        "slug": "basketball-main-1",
        "sport": "Basketball",
        "venue_group": "Main Campus",
        "name": "Basketball Court 1 (Main)",
        "short_name": "Court 1",
        "capacity": 10,
        "surface_note": "Outdoor acrylic full-court, floodlit",
    },
    {
        "slug": "basketball-main-2",
        "sport": "Basketball",
        "venue_group": "Main Campus",
        "name": "Basketball Court 2 (Main)",
        "short_name": "Court 2",
        "capacity": 10,
        "surface_note": "Outdoor acrylic full-court, east ring",
    },
    # Volleyball: 2 courts
    {
        "slug": "volleyball-main-1",
        "sport": "Volleyball",
        "venue_group": "Main Campus",
        "name": "Volleyball Court 1 (Main)",
        "short_name": "Court 1",
        "capacity": 12,
        "surface_note": "Outdoor clay/sand court, floodlit",
    },
    {
        "slug": "volleyball-main-2",
        "sport": "Volleyball",
        "venue_group": "Main Campus",
        "name": "Volleyball Court 2 (Main)",
        "short_name": "Court 2",
        "capacity": 12,
        "surface_note": "Outdoor clay/sand court, practice side",
    },
    # Tennis (Court Tennis): 1 court
    {
        "slug": "tennis-main-1",
        "sport": "Tennis",
        "venue_group": "Main Campus",
        "name": "Tennis Court 1 (Main)",
        "short_name": "Court 1",
        "capacity": 4,
        "surface_note": "Hard court, fenced enclosure, night lighting",
    },
    # Squash: 1 court
    {
        "slug": "squash-main-1",
        "sport": "Squash",
        "venue_group": "Main Campus",
        "name": "Squash Court 1 (Main)",
        "short_name": "Court 1",
        "capacity": 2,
        "surface_note": "Indoor glass-back court, wooden floor",
    },
    # Football: 1 field
    {
        "slug": "football-main-1",
        "sport": "Football",
        "venue_group": "Main Campus",
        "name": "Football Field 1 (Main)",
        "short_name": "Field 1",
        "capacity": 22,
        "surface_note": "Full-size grass pitch with goalposts",
    },
    # Cricket: 1 field
    {
        "slug": "cricket-main-1",
        "sport": "Cricket",
        "venue_group": "Main Campus",
        "name": "Cricket Field 1 (Main)",
        "short_name": "Field 1",
        "capacity": 22,
        "surface_note": "Full ground with turf/mat center pitch",
    },
    # Table Tennis: 3 tables (Main)
    {
        "slug": "tt-main-1",
        "sport": "Table Tennis",
        "venue_group": "Main Campus",
        "name": "Table Tennis Table 1 (Main)",
        "short_name": "Table 1",
        "capacity": 4,
        "surface_note": "SAC Indoor Arena, competition table",
    },
    {
        "slug": "tt-main-2",
        "sport": "Table Tennis",
        "venue_group": "Main Campus",
        "name": "Table Tennis Table 2 (Main)",
        "short_name": "Table 2",
        "capacity": 4,
        "surface_note": "SAC Indoor Arena, center table",
    },
    {
        "slug": "tt-main-3",
        "sport": "Table Tennis",
        "venue_group": "Main Campus",
        "name": "Table Tennis Table 3 (Main)",
        "short_name": "Table 3",
        "capacity": 4,
        "surface_note": "SAC Indoor Arena, practice table",
    },
    # Hostel B Wing: 1 Badminton court, 2 Table Tennis tables
    {
        "slug": "hostel-b-badminton-1",
        "sport": "Badminton",
        "venue_group": "Hostel B Wing",
        "name": "Hostel B Wing Badminton Court",
        "short_name": "B-Wing Court",
        "capacity": 4,
        "surface_note": "Hostel B Wing courtyard, casual & late-night play",
    },
    {
        "slug": "hostel-b-tt-1",
        "sport": "Table Tennis",
        "venue_group": "Hostel B Wing",
        "name": "Hostel B Wing TT Table 1",
        "short_name": "B-Wing TT 1",
        "capacity": 4,
        "surface_note": "Hostel B Wing common room, near entrance",
    },
    {
        "slug": "hostel-b-tt-2",
        "sport": "Table Tennis",
        "venue_group": "Hostel B Wing",
        "name": "Hostel B Wing TT Table 2",
        "short_name": "B-Wing TT 2",
        "capacity": 4,
        "surface_note": "Hostel B Wing common room, window side",
    },
]


def _fmt_12h(hour: int, minute: int) -> str:
    suffix = "AM" if hour < 12 else "PM"
    h = hour % 12 or 12
    return f"{h}:{minute:02d} {suffix}"


def generate_time_slots():
    """Generate daily slots from 6:00 AM to 10:45 PM.

    16 full 1-hour slots (06:00-07:00 ... 21:00-22:00) plus a clearly labeled
    final 45-minute closing slot (22:00-22:45).
    """
    slots = []
    for hour in range(6, 22):
        start_24 = f"{hour:02d}:00"
        end_24 = f"{hour + 1:02d}:00"
        slots.append(
            {
                "slot_key": f"{start_24}-{end_24}",
                "start_time": start_24,
                "end_time": end_24,
                "label": f"{start_24}–{end_24}",
                "display_12h": f"{_fmt_12h(hour, 0)} – {_fmt_12h(hour + 1, 0)}",
                "duration_minutes": 60,
                "is_closing": False,
                "badge": None,
                "period": (
                    "Morning"
                    if hour < 12
                    else "Afternoon"
                    if hour < 17
                    else "Evening"
                ),
            }
        )
    # Final 45-minute closing slot (10:00 PM - 10:45 PM)
    slots.append(
        {
            "slot_key": "22:00-22:45",
            "start_time": "22:00",
            "end_time": "22:45",
            "label": "22:00–22:45",
            "display_12h": "10:00 PM – 10:45 PM",
            "duration_minutes": 45,
            "is_closing": True,
            "badge": "45-min closing slot",
            "period": "Night",
        }
    )
    return slots


TIME_SLOTS = generate_time_slots()
TIME_SLOTS_BY_KEY = {s["slot_key"]: s for s in TIME_SLOTS}

PUBLIC_CHANNELS = [
    {
        "slug": "general-lounge",
        "name": "Public Lounge",
        "description": "Campus-wide sports banter, tournaments, and pickup calls.",
        "sport": None,
        "type": "public",
    },
    {
        "slug": "badminton",
        "name": "Badminton",
        "description": "Main courts (1–3) & doubles partner finder.",
        "sport": "Badminton",
        "type": "sport",
    },
    {
        "slug": "basketball",
        "name": "Basketball",
        "description": "Full-court runs, 3v3s & evening scrimmages.",
        "sport": "Basketball",
        "type": "sport",
    },
    {
        "slug": "volleyball",
        "name": "Volleyball",
        "description": "Evening sets, rotation practice & match calls.",
        "sport": "Volleyball",
        "type": "sport",
    },
    {
        "slug": "tennis",
        "name": "Tennis",
        "description": "Singles rallies, doubles & court timing.",
        "sport": "Tennis",
        "type": "sport",
    },
    {
        "slug": "squash",
        "name": "Squash",
        "description": "1v1 ladder games & solo hitting partners.",
        "sport": "Squash",
        "type": "sport",
    },
    {
        "slug": "football",
        "name": "Football",
        "description": "Morning drills, 7-a-side & full-field friendlies.",
        "sport": "Football",
        "type": "sport",
    },
    {
        "slug": "cricket",
        "name": "Cricket",
        "description": "Net sessions, tennis-ball matches & weekend games.",
        "sport": "Cricket",
        "type": "sport",
    },
    {
        "slug": "table-tennis",
        "name": "Table Tennis",
        "description": "SAC Tables 1–3 rallies & casual matches.",
        "sport": "Table Tennis",
        "type": "sport",
    },
    {
        "slug": "hostel-b-wing",
        "name": "Hostel B Wing",
        "description": "B-Wing Badminton court & TT tables late-night action.",
        "sport": None,
        "type": "sport",
    },
]
