import hashlib
import hmac
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent / "codazc.db"


@contextmanager
def get_connection():
    """Yield a SQLite connection configured with dict-like Row access."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create all Codazc SQLite tables if they do not already exist."""
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                plan TEXT NOT NULL DEFAULT 'free',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_chat_session
                ON chat_history (session_id, id);

            CREATE TABLE IF NOT EXISTS enrollments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_email TEXT NOT NULL,
                course_name TEXT NOT NULL,
                plan_type TEXT NOT NULL DEFAULT 'free',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_email, course_name)
            );

            CREATE TABLE IF NOT EXISTS event_rsvps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_email TEXT NOT NULL,
                event_id TEXT NOT NULL,
                event_title TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_email, event_id)
            );
            """
        )


def hash_password(password: str) -> str:
    """Hash a password with a random 16-byte salt using PBKDF2-HMAC-SHA256."""
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored salt$digest PBKDF2 hash."""
    try:
        salt_hex, digest_hex = stored_hash.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return hmac.compare_digest(candidate, expected)


def create_user(name: str, email: str, password: str, plan: str = "free") -> dict[str, Any]:
    """Insert a new user with hashed password and return public user fields."""
    norm_email = email.strip().lower()
    pw_hash = hash_password(password)
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash, plan) VALUES (?, ?, ?, ?)",
            (name.strip(), norm_email, pw_hash, plan),
        )
        row = conn.execute(
            "SELECT id, name, email, plan, created_at FROM users WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
    return dict(row)


def get_user_by_email(email: str) -> dict[str, Any] | None:
    """Fetch full user record by email (case-insensitive)."""
    norm_email = email.strip().lower()
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, name, email, password_hash, plan, created_at FROM users WHERE email = ?",
            (norm_email,),
        ).fetchone()
    return dict(row) if row else None


def save_chat_message(session_id: str, role: str, content: str) -> dict[str, Any]:
    """Persist a single chat turn message ('user' or 'model') to chat_history."""
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO chat_history (session_id, role, content) VALUES (?, ?, ?)",
            (session_id, role, content),
        )
        row = conn.execute(
            "SELECT id, session_id, role, content, created_at FROM chat_history WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
    return dict(row)


def get_recent_chat_messages(session_id: str, limit: int = 8) -> list[dict[str, Any]]:
    """Return the last N messages for a session in chronological order."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, session_id, role, content, created_at
            FROM chat_history
            WHERE session_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (session_id, limit),
        ).fetchall()
    return [dict(r) for r in reversed(rows)]


def get_all_chat_history(session_id: str) -> list[dict[str, Any]]:
    """Return full chronological chat history for a session."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, session_id, role, content, created_at
            FROM chat_history
            WHERE session_id = ?
            ORDER BY id ASC
            """,
            (session_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def clear_chat_history(session_id: str) -> int:
    """Delete all chat messages for a session and return removed row count."""
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM chat_history WHERE session_id = ?",
            (session_id,),
        )
        return cursor.rowcount


def add_enrollment(user_email: str, course_name: str, plan_type: str = "free") -> dict[str, Any]:
    """Record a course enrollment idempotently and upgrade user plan if premium."""
    norm_email = user_email.strip().lower()
    norm_plan = "premium" if plan_type.strip().lower() == "premium" else "free"
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO enrollments (user_email, course_name, plan_type)
            VALUES (?, ?, ?)
            ON CONFLICT(user_email, course_name) DO UPDATE SET plan_type = excluded.plan_type
            """,
            (norm_email, course_name.strip(), norm_plan),
        )
        if norm_plan == "premium":
            conn.execute(
                "UPDATE users SET plan = 'premium' WHERE email = ?",
                (norm_email,),
            )
        row = conn.execute(
            """
            SELECT id, user_email, course_name, plan_type, created_at
            FROM enrollments
            WHERE user_email = ? AND course_name = ?
            """,
            (norm_email, course_name.strip()),
        ).fetchone()
    return dict(row)


def get_enrollments_by_email(email: str) -> list[dict[str, Any]]:
    """List all course enrollments for a given user email."""
    norm_email = email.strip().lower()
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, user_email, course_name, plan_type, created_at
            FROM enrollments
            WHERE user_email = ?
            ORDER BY id DESC
            """,
            (norm_email,),
        ).fetchall()
    return [dict(r) for r in rows]


def toggle_event_rsvp(user_email: str, event_id: str, event_title: str) -> tuple[bool, list[dict[str, Any]]]:
    """Toggle an event RSVP for a user; returns (is_registered, current_rsvps)."""
    norm_email = user_email.strip().lower()
    clean_id = event_id.strip()
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM event_rsvps WHERE user_email = ? AND event_id = ?",
            (norm_email, clean_id),
        ).fetchone()
        if existing:
            conn.execute(
                "DELETE FROM event_rsvps WHERE user_email = ? AND event_id = ?",
                (norm_email, clean_id),
            )
            registered = False
        else:
            conn.execute(
                "INSERT INTO event_rsvps (user_email, event_id, event_title) VALUES (?, ?, ?)",
                (norm_email, clean_id, event_title.strip()),
            )
            registered = True

        rows = conn.execute(
            """
            SELECT id, user_email, event_id, event_title, created_at
            FROM event_rsvps
            WHERE user_email = ?
            ORDER BY id DESC
            """,
            (norm_email,),
        ).fetchall()
    return registered, [dict(r) for r in rows]


def get_event_rsvps_by_email(email: str) -> list[dict[str, Any]]:
    """List all event RSVPs for a given user email."""
    norm_email = email.strip().lower()
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, user_email, event_id, event_title, created_at
            FROM event_rsvps
            WHERE user_email = ?
            ORDER BY id DESC
            """,
            (norm_email,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_dashboard_summary(email: str) -> dict[str, Any]:
    """Aggregate enrollment, RSVP, and Fede AI question counts for the dashboard."""
    norm_email = email.strip().lower()
    with get_connection() as conn:
        enrollments = [
            dict(r)
            for r in conn.execute(
                "SELECT id, course_name, plan_type, created_at FROM enrollments WHERE user_email = ? ORDER BY id DESC",
                (norm_email,),
            ).fetchall()
        ]
        rsvps = [
            dict(r)
            for r in conn.execute(
                "SELECT id, event_id, event_title, created_at FROM event_rsvps WHERE user_email = ? ORDER BY id DESC",
                (norm_email,),
            ).fetchall()
        ]
        fede_count_row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM chat_history WHERE role = 'user'"
        ).fetchone()
        recent_questions = [
            dict(r)
            for r in conn.execute(
                "SELECT session_id, content, created_at FROM chat_history WHERE role = 'user' ORDER BY id DESC LIMIT 5"
            ).fetchall()
        ]
    return {
        "email": norm_email,
        "enrolled_count": len(enrollments),
        "rsvp_count": len(rsvps),
        "fede_questions_count": fede_count_row["cnt"] if fede_count_row else 0,
        "enrollments": enrollments,
        "rsvps": rsvps,
        "recent_fede_questions": recent_questions,
    }
