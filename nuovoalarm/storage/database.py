from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class Database:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def connect(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        return conn

    def _initialize(self):
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY, value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS medications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    compartment TEXT,
                    active INTEGER NOT NULL DEFAULT 1,
                    created_utc TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS medication_schedules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    medication_id INTEGER NOT NULL REFERENCES medications(id),
                    local_time TEXT NOT NULL,
                    timezone TEXT NOT NULL,
                    recurrence TEXT NOT NULL DEFAULT 'daily',
                    enabled INTEGER NOT NULL DEFAULT 1
                );
                CREATE TABLE IF NOT EXISTS medication_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    schedule_id INTEGER,
                    medication_id INTEGER,
                    occurrence_key TEXT,
                    event_type TEXT NOT NULL,
                    timestamp_utc TEXT NOT NULL,
                    details TEXT,
                    UNIQUE(occurrence_key, event_type)
                );
                CREATE TABLE IF NOT EXISTS system_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    severity TEXT NOT NULL DEFAULT 'INFO',
                    timestamp_utc TEXT NOT NULL,
                    details TEXT
                );
            """)

    def get_setting(self, key: str):
        with self.connect() as db:
            row = db.execute("SELECT value FROM app_settings WHERE key=?", (key,)).fetchone()
            return row["value"] if row else None

    def set_setting(self, key: str, value: str | None):
        with self.connect() as db:
            if value is None:
                db.execute("DELETE FROM app_settings WHERE key=?", (key,))
            else:
                db.execute("INSERT INTO app_settings(key,value) VALUES(?,?) "
                           "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))

    def add_medication(self, name: str, compartment: str | None) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as db:
            cur = db.execute("INSERT INTO medications(name,compartment,created_utc) VALUES(?,?,?)",
                             (name, compartment, now))
            return int(cur.lastrowid)

    def list_medications(self):
        with self.connect() as db:
            return db.execute("SELECT id,name,compartment,active FROM medications ORDER BY name COLLATE NOCASE").fetchall()

    def add_event(self, event_type: str, details: str = "", severity: str = "INFO"):
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as db:
            db.execute("INSERT INTO system_events(event_type,severity,timestamp_utc,details) VALUES(?,?,?,?)",
                       (event_type, severity, now, details))

    def recent_events(self, limit: int = 100):
        with self.connect() as db:
            return db.execute("SELECT event_type,severity,timestamp_utc,details FROM system_events ORDER BY id DESC LIMIT ?",
                              (limit,)).fetchall()
