"""LNMIIT SportsConnect HTTP server (API + static frontend + uploads)."""

import json
import mimetypes
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from backend import handlers
from backend.config import DB_PATH, PUBLIC_DIR, UPLOADS_DIR
from backend.db import get_connection
from backend.seed import seed_database

DEFAULT_PORT = int(os.environ.get("PORT", "8080"))
HOST = os.environ.get("HOST", "127.0.0.1")

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")


def _extract_token(headers) -> str:
    auth = headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return headers.get("X-Session-Token", "").strip()


class SportsConnectHandler(BaseHTTPRequestHandler):
    db_path = DB_PATH
    uploads_dir = UPLOADS_DIR

    def log_message(self, format, *args):  # noqa: A002
        if os.environ.get("QUIET_LOGS") != "1":
            sys.stderr.write(f"[SportsConnect] {self.address_string()} - {format % args}\n")

    def _send_json(self, payload, status: int = 200):
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-Session-Token")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json_body(self) -> dict:
        length_str = self.headers.get("Content-Length", "0")
        try:
            length = int(length_str)
        except ValueError:
            return {}
        if length <= 0:
            return {}
        if length > 5 * 1024 * 1024:
            raise handlers.APIError("Request payload is too large (max 5 MB).", status=413)
        raw = self.rfile.read(length)
        if not raw:
            return {}
        try:
            parsed = json.loads(raw.decode("utf-8"))
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            raise handlers.APIError("Invalid JSON request body.", status=400)

    def _serve_file(self, base_dir: Path, rel_path: str, fallback_index: bool = False):
        safe_rel = unquote(rel_path).lstrip("/")
        if not safe_rel:
            safe_rel = "index.html"
        target = (base_dir / safe_rel).resolve()
        try:
            target.relative_to(base_dir.resolve())
        except ValueError:
            self._send_json({"error": "Forbidden"}, status=403)
            return

        if not target.is_file():
            if fallback_index and "." not in Path(safe_rel).name:
                target = (base_dir / "index.html").resolve()
            else:
                self._send_json({"error": "Not found"}, status=404)
                return

        mime, _ = mimetypes.guess_type(str(target))
        content = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime or "application/octet-stream")
        self.send_header("Content-Length", str(len(content)))
        if target.suffix in (".js", ".css", ".html"):
            self.send_header("Cache-Control", "no-cache")
        else:
            self.send_header("Cache-Control", "public, max-age=3600")
        self.end_headers()
        self.wfile.write(content)

    def _dispatch_api(self, method: str, path: str, query: dict):
        token = _extract_token(self.headers)
        body = {} if method in ("GET", "OPTIONS") else self._read_json_body()
        conn = get_connection(self.db_path)
        try:
            result = self._route_api(conn, method, path, query, body, token)
            if isinstance(result, tuple):
                payload, status = result
            else:
                payload, status = result, 200
            self._send_json(payload, status=status)
        except handlers.APIError as exc:
            self._send_json({"error": exc.message}, status=exc.status)
        except Exception as exc:
            sys.stderr.write(f"[ERROR] {method} {path}: {exc}\n")
            self._send_json({"error": "Internal server error."}, status=500)
        finally:
            conn.close()

    def _route_api(self, conn, method: str, path: str, query: dict, body: dict, token: str):
        # Meta & health
        if path == "/api/health" and method == "GET":
            return {"status": "ok"}
        if path == "/api/meta" and method == "GET":
            return handlers.handle_get_meta(conn, query, body, token)
        if path == "/api/demo-accounts" and method == "GET":
            return handlers.handle_demo_accounts(conn, query, body, token)

        # Auth
        if path == "/api/auth/register" and method == "POST":
            return handlers.handle_register(conn, query, body, token)
        if path == "/api/auth/login" and method == "POST":
            return handlers.handle_login(conn, query, body, token)
        if path == "/api/auth/logout" and method == "POST":
            return handlers.handle_logout(conn, query, body, token)
        if path == "/api/auth/me" and method == "GET":
            return handlers.handle_me(conn, query, body, token)

        # Profile & dashboard
        if path == "/api/profile" and method in ("PUT", "PATCH", "POST"):
            return handlers.handle_update_profile(conn, query, body, token)
        if path == "/api/dashboard" and method == "GET":
            return handlers.handle_dashboard(conn, query, body, token)

        # Students & Friends
        if path == "/api/students" and method == "GET":
            return handlers.handle_search_students(conn, query, body, token)
        if path == "/api/friends" and method == "GET":
            return handlers.handle_get_friends(conn, query, body, token)
        if path == "/api/friends/request" and method == "POST":
            return handlers.handle_send_friend_request(conn, query, body, token)
        if path == "/api/friends/respond" and method == "POST":
            return handlers.handle_respond_friend_request(conn, query, body, token)
        m = re.match(r"^/api/friends/(\d+)$", path)
        if m and method == "DELETE":
            return handlers.handle_remove_friend(conn, m.group(1), token)

        # Courts & Schedule & Lobbies
        if path == "/api/courts" and method == "GET":
            return handlers.handle_get_courts(conn, query, body, token)
        if path == "/api/schedule" and method == "GET":
            return handlers.handle_get_schedule(conn, query, body, token)
        if path == "/api/slots/interest" and method == "POST":
            return handlers.handle_set_interest(conn, query, body, token)
        if path == "/api/slots/interest" and method == "DELETE":
            return handlers.handle_remove_interest(conn, query, body, token)
        if path == "/api/lobbies" and method == "POST":
            return handlers.handle_create_lobby(conn, query, body, token)
        m = re.match(r"^/api/lobbies/(\d+)/join$", path)
        if m and method == "POST":
            return handlers.handle_join_lobby(conn, m.group(1), token)
        m = re.match(r"^/api/lobbies/(\d+)/leave$", path)
        if m and method == "POST":
            return handlers.handle_leave_lobby(conn, m.group(1), token)
        m = re.match(r"^/api/lobbies/(\d+)$", path)
        if m and method == "DELETE":
            return handlers.handle_delete_lobby(conn, m.group(1), token)

        # Chats
        if path == "/api/chats/channels" and method == "GET":
            return handlers.handle_list_channels(conn, query, body, token)
        m = re.match(r"^/api/chats/channels/(\d+)/messages$", path)
        if m and method == "GET":
            return handlers.handle_get_messages(conn, m.group(1), query, token)
        if m and method == "POST":
            return handlers.handle_post_message(conn, m.group(1), body, token)
        if path == "/api/chats/groups" and method == "POST":
            return handlers.handle_create_group_chat(conn, query, body, token)
        if path == "/api/chats/dm" and method == "POST":
            return handlers.handle_start_dm(conn, query, body, token)

        # Complaints
        if path == "/api/complaints" and method == "GET":
            return handlers.handle_list_complaints(conn, query, body, token)
        if path == "/api/complaints" and method == "POST":
            return handlers.handle_create_complaint(conn, query, body, token)
        m = re.match(r"^/api/complaints/(\d+)/upvote$", path)
        if m and method == "POST":
            return handlers.handle_upvote_complaint(conn, m.group(1), token)
        m = re.match(r"^/api/complaints/(\d+)$", path)
        if m and method in ("PATCH", "PUT"):
            return handlers.handle_update_complaint(conn, m.group(1), body, token)

        raise handlers.APIError(f"Endpoint not found: {method} {path}", status=404)

    def _handle_request(self, method: str):
        parsed = urlparse(self.path)
        path = parsed.path
        query = {k: v[0] for k, v in parse_qs(parsed.query).items()}

        if path.startswith("/api/"):
            self._dispatch_api(method, path, query)
        elif path.startswith("/uploads/") and method == "GET":
            self._serve_file(self.uploads_dir, path[len("/uploads/"):], fallback_index=False)
        elif method == "GET":
            self._serve_file(PUBLIC_DIR, path, fallback_index=True)
        else:
            self._send_json({"error": "Method not allowed"}, status=405)

    def do_OPTIONS(self):
        self._send_json({}, status=204)

    def do_GET(self):
        self._handle_request("GET")

    def do_POST(self):
        self._handle_request("POST")

    def do_PUT(self):
        self._handle_request("PUT")

    def do_PATCH(self):
        self._handle_request("PATCH")

    def do_DELETE(self):
        self._handle_request("DELETE")


def create_server(host: str = HOST, port: int = DEFAULT_PORT):
    seed_database(DB_PATH, force_demo_data=False)
    server = ThreadingHTTPServer((host, port), SportsConnectHandler)
    return server


def main():
    port = DEFAULT_PORT
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass
    server = create_server(HOST, port)
    print(f"LNMIIT SportsConnect running at http://{HOST}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
