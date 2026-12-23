"""Zero-dependency SQLite WAL store (blind ballots, scrypt RBAC, append-only appeals)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
from pathlib import Path
import secrets
import sqlite3

VALID_ROLES = {"organizer", "judge", "reviewer", "readonly"}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _hash_password(password: str, salt: bytes | None = None) -> str:
    if len(password) < 8:
        raise ValueError("Passphrase must be at least 8 characters")
    s = salt or secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=s, n=16384, r=8, p=1, dklen=32)
    return f"scrypt${s.hex()}${dk.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        algo, salt_hex, hash_hex = stored.split("$", 2)
        if algo != "scrypt":
            return False
        s = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
        actual = hashlib.scrypt(password.encode("utf-8"), salt=s, n=16384, r=8, p=1, dklen=32)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


class LocalStore:
    """Opt-in persistent store (default Kairos replay mode remains completely stateless)."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                role TEXT NOT NULL,
                pw_hash TEXT NOT NULL,
                created_utc TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                username TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
                csrf_token TEXT NOT NULL,
                expires_utc TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS ballots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                team TEXT NOT NULL,
                judge TEXT NOT NULL,
                pitch INTEGER NOT NULL CHECK(pitch BETWEEN 1 AND 5),
                delivery INTEGER NOT NULL CHECK(delivery BETWEEN 1 AND 5),
                timestamp TEXT NOT NULL,
                justification TEXT NOT NULL,
                reason TEXT NOT NULL,
                receipt_sha256 TEXT NOT NULL,
                locked_utc TEXT NOT NULL,
                UNIQUE(team, judge)
            );
            CREATE TABLE IF NOT EXISTS appeals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                team TEXT NOT NULL,
                area TEXT NOT NULL,
                submitted_by TEXT NOT NULL,
                note TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                resolution TEXT,
                created_utc TEXT NOT NULL
            );
            """
        )
        self.conn.commit()

    def create_user(self, username: str, role: str, password: str) -> None:
        if role not in VALID_ROLES:
            raise ValueError(f"Role must be one of {sorted(VALID_ROLES)}")
        pw_hash = _hash_password(password)
        self.conn.execute(
            "INSERT INTO users (username, role, pw_hash, created_utc) VALUES (?, ?, ?, ?)",
            (username, role, pw_hash, _now_iso()),
        )
        self.conn.commit()

    def login(self, username: str, password: str, *, ttl_hours: int = 12) -> dict[str, str] | None:
        row = self.conn.execute("SELECT username, role, pw_hash FROM users WHERE username = ?", (username,)).fetchone()
        if not row or not _verify_password(password, row["pw_hash"]):
            return None
        token = secrets.token_urlsafe(32)
        csrf = secrets.token_urlsafe(24)
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        expires = (datetime.now(timezone.utc) + timedelta(hours=ttl_hours)).isoformat()
        self.conn.execute(
            "INSERT INTO sessions (token_hash, username, csrf_token, expires_utc) VALUES (?, ?, ?, ?)",
            (token_hash, username, csrf, expires),
        )
        self.conn.commit()
        return {"session_token": token, "csrf_token": csrf, "role": row["role"], "expires_utc": expires}

    def check_session(self, token: str, *, required_roles: set[str] | None = None) -> dict[str, str] | None:
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        row = self.conn.execute(
            """
            SELECT s.username, s.csrf_token, s.expires_utc, u.role
            FROM sessions s JOIN users u ON u.username = s.username
            WHERE s.token_hash = ?
            """,
            (token_hash,),
        ).fetchone()
        if not row:
            return None
        if datetime.fromisoformat(row["expires_utc"]) <= datetime.now(timezone.utc):
            return None
        if required_roles and row["role"] not in required_roles:
            return None
        return {"username": row["username"], "role": row["role"], "csrf_token": row["csrf_token"]}

    def lock_ballot(self, record: dict) -> dict[str, str]:
        canonical = json.dumps(record, sort_keys=True, separators=(",", ":"))
        receipt = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        locked_utc = _now_iso()
        self.conn.execute(
            """
            INSERT INTO ballots (team, judge, pitch, delivery, timestamp, justification, reason, receipt_sha256, locked_utc)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["team"],
                record["judge"],
                int(record["pitch"]),
                int(record["delivery"]),
                record["timestamp"],
                record["justification"],
                record.get("reason", ""),
                receipt,
                locked_utc,
            ),
        )
        self.conn.commit()
        return {"receipt_sha256": receipt, "locked_utc": locked_utc}

    def open_appeal(self, team: str, area: str, submitted_by: str, note: str) -> int:
        cur = self.conn.execute(
            "INSERT INTO appeals (team, area, submitted_by, note, created_utc) VALUES (?, ?, ?, ?, ?)",
            (team, area, submitted_by, note, _now_iso()),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def resolve_appeal(self, appeal_id: int, resolution: str) -> None:
        self.conn.execute(
            "UPDATE appeals SET status = 'resolved', resolution = ? WHERE id = ?",
            (resolution, appeal_id),
        )
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()
