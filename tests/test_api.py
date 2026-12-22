"""End-to-end API tests for LNMIIT SportsConnect."""

import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

os.environ["QUIET_LOGS"] = "1"

import server
from backend.seed import seed_database


class SportsConnectAPITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmpdir = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmpdir.name) / "test.db"
        cls.uploads_dir = Path(cls.tmpdir.name) / "uploads"
        seed_database(cls.db_path, force_demo_data=True)

        class TestHandler(server.SportsConnectHandler):
            db_path = cls.db_path
            uploads_dir = cls.uploads_dir

        cls.httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), TestHandler)
        cls.port = cls.httpd.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.tmpdir.cleanup()

    def req(self, method, path, body=None, token=None):
        headers = {}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if token:
            headers["Authorization"] = f"Bearer {token}"
        r = Request(f"{self.base}{path}", data=data, headers=headers, method=method)
        try:
            with urlopen(r) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    def login_demo(self, email="aarav.sharma@lnmiit.ac.in"):
        st, data = self.req("POST", "/api/auth/login", {"email": email, "password": "demo1234"})
        self.assertEqual(st, 200)
        return data["token"], data["user"]

    def test_01_venues_and_time_slots_exact(self):
        st, meta = self.req("GET", "/api/meta")
        self.assertEqual(st, 200)
        courts = meta["courts"]
        self.assertEqual(len(courts), 17)

        # Verify exact counts
        main_badm = [c for c in courts if c["sport"] == "Badminton" and c["venue_group"] == "Main Campus"]
        bwing_badm = [c for c in courts if c["sport"] == "Badminton" and c["venue_group"] == "Hostel B Wing"]
        bwing_tt = [c for c in courts if c["sport"] == "Table Tennis" and c["venue_group"] == "Hostel B Wing"]
        main_tt = [c for c in courts if c["sport"] == "Table Tennis" and c["venue_group"] == "Main Campus"]
        self.assertEqual(len(main_badm), 3)
        self.assertEqual(len(bwing_badm), 1)
        self.assertEqual(len(main_tt), 3)
        self.assertEqual(len(bwing_tt), 2)
        self.assertEqual(len([c for c in courts if c["sport"] == "Basketball"]), 2)
        self.assertEqual(len([c for c in courts if c["sport"] == "Volleyball"]), 2)
        self.assertEqual(len([c for c in courts if c["sport"] == "Tennis"]), 1)
        self.assertEqual(len([c for c in courts if c["sport"] == "Squash"]), 1)
        self.assertEqual(len([c for c in courts if c["sport"] == "Football"]), 1)
        self.assertEqual(len([c for c in courts if c["sport"] == "Cricket"]), 1)

        # Verify time slots (06:00 -> 22:45)
        slots = meta["time_slots"]
        self.assertEqual(len(slots), 17)
        self.assertEqual(slots[0]["slot_key"], "06:00-07:00")
        self.assertEqual(slots[-2]["slot_key"], "21:00-22:00")
        self.assertEqual(slots[-1]["slot_key"], "22:00-22:45")
        self.assertTrue(slots[-1]["is_closing"])
        self.assertEqual(slots[-1]["badge"], "45-min closing slot")

    def test_02_email_validation_and_dev_mode(self):
        st, err = self.req(
            "POST",
            "/api/auth/register",
            {
                "email": "tester@gmail.com",
                "password": "password123",
                "full_name": "Test User",
                "dev_mode": False,
            },
        )
        self.assertEqual(st, 400)
        self.assertIn("lnmiit.ac.in", err["error"])

        # Dev mode toggle allows non-@lnmiit.ac.in email
        st, res = self.req(
            "POST",
            "/api/auth/register",
            {
                "email": "devtester@example.com",
                "password": "password123",
                "full_name": "Dev Tester",
                "dev_mode": True,
            },
        )
        self.assertEqual(st, 201)
        token = res["token"]
        self.assertFalse(res["user"]["is_onboarded"])

        # Complete onboarding profile
        st, prof = self.req(
            "PUT",
            "/api/profile",
            {
                "full_name": "Dev Tester",
                "roll_number": "25UCS999",
                "bio": "Testing SportsConnect",
                "batch": "Y25",
                "branch": "CSE",
                "hostel": "Hostel B Wing",
                "sports": [{"sport": "Squash", "skill_level": "Intermediate"}],
            },
            token=token,
        )
        self.assertEqual(st, 200)
        self.assertTrue(prof["user"]["is_onboarded"])
        self.assertEqual(prof["user"]["sports"][0]["sport"], "Squash")

    def test_03_double_booking_prevented_and_waitlist(self):
        tok_a, _ = self.login_demo("aarav.sharma@lnmiit.ac.in")
        tok_d, _ = self.login_demo("diya.mehta@lnmiit.ac.in")
        tok_k, _ = self.login_demo("kabir.verma@lnmiit.ac.in")

        _, meta = self.req("GET", "/api/meta")
        squash_id = [c["id"] for c in meta["courts"] if c["sport"] == "Squash"][0]
        target_date = "2026-12-28"

        # Create 2-player lobby on Squash Court 1
        st, lob = self.req(
            "POST",
            "/api/lobbies",
            {
                "court_id": squash_id,
                "slot_date": target_date,
                "slot_key": "16:00-17:00",
                "title": "Squash Ladder Match",
                "skill_level": "Intermediate",
                "max_players": 2,
            },
            token=tok_a,
        )
        self.assertEqual(st, 201)
        lobby_id = lob["id"]

        # Attempt double booking same court + date + slot -> 409 Conflict!
        st, dup = self.req(
            "POST",
            "/api/lobbies",
            {
                "court_id": squash_id,
                "slot_date": target_date,
                "slot_key": "16:00-17:00",
                "title": "Duplicate Booking",
                "max_players": 2,
            },
            token=tok_d,
        )
        self.assertEqual(st, 409)

        # Diya joins as 2nd player (lobby becomes full)
        st, j1 = self.req("POST", f"/api/lobbies/{lobby_id}/join", token=tok_d)
        self.assertEqual(st, 200)
        self.assertEqual(j1["role"], "player")

        # Kabir joins -> automatically waitlisted!
        st, j2 = self.req("POST", f"/api/lobbies/{lobby_id}/join", token=tok_k)
        self.assertEqual(st, 200)
        self.assertEqual(j2["role"], "waitlist")

        # Diya leaves -> Kabir gets promoted to player!
        st, lv = self.req("POST", f"/api/lobbies/{lobby_id}/leave", token=tok_d)
        self.assertEqual(st, 200)
        self.assertIsNotNone(lv["promoted_user_id"])

    def test_04_friends_and_private_chat_access(self):
        tok_a, aarav = self.login_demo("aarav.sharma@lnmiit.ac.in")
        tok_k, kabir = self.login_demo("kabir.verma@lnmiit.ac.in")
        tok_r, _ = self.login_demo("rohan.patel@lnmiit.ac.in")

        # Aarav creates private group with Kabir only
        st, grp = self.req(
            "POST",
            "/api/chats/groups",
            {"name": "Secret Match Plan", "member_ids": [kabir["id"]]},
            token=tok_a,
        )
        self.assertEqual(st, 201)
        ch_id = grp["id"]

        # Kabir can read it
        st, msgs = self.req("GET", f"/api/chats/channels/{ch_id}/messages", token=tok_k)
        self.assertEqual(st, 200)
        self.assertGreaterEqual(len(msgs["messages"]), 1)

        # Rohan (not a member) is blocked with 403!
        st, denied = self.req("GET", f"/api/chats/channels/{ch_id}/messages", token=tok_r)
        self.assertEqual(st, 403)

    def test_05_complaints_surface_on_schedule_and_resolve(self):
        tok_a, _ = self.login_demo("aarav.sharma@lnmiit.ac.in")
        _, meta = self.req("GET", "/api/meta")
        bwing_tt2 = [c["id"] for c in meta["courts"] if c["slug"] == "hostel-b-tt-2"][0]

        st, created = self.req(
            "POST",
            "/api/complaints",
            {
                "court_id": bwing_tt2,
                "category": "Equipment / Table",
                "severity": "High",
                "title": "Table leg wobble on B-Wing TT 2",
                "description": "Front-right leg rubber pad is missing, causing noticeable tilt.",
            },
            token=tok_a,
        )
        self.assertEqual(st, 201)
        comp_id = created["id"]

        # Confirm warning shows up on schedule
        st, sch = self.req("GET", f"/api/schedule?date=2026-12-22&court_id={bwing_tt2}", token=tok_a)
        self.assertEqual(st, 200)
        self.assertEqual(sch["courts"][0]["active_issue_count"], 1)
        self.assertTrue(sch["slots"][f"{bwing_tt2}|18:00-19:00"]["has_issue"])

        # Resolve complaint -> warning clears!
        st, upd = self.req(
            "PATCH",
            f"/api/complaints/{comp_id}",
            {"status": "Resolved", "resolution_note": "Replaced rubber pad."},
            token=tok_a,
        )
        self.assertEqual(st, 200)
        st, sch2 = self.req("GET", f"/api/schedule?date=2026-12-22&court_id={bwing_tt2}", token=tok_a)
        self.assertEqual(sch2["courts"][0]["active_issue_count"], 0)


if __name__ == "__main__":
    unittest.main()
