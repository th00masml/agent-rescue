"""Append-only SQLite audit events. Never store raw credentials or full prompts."""
import json
import sqlite3
from datetime import datetime, timezone


class AuditJournal:
    def __init__(self, path='agent_rescue.sqlite3'):
        self.path = str(path)
        with self._connect() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS execution_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                operation_id TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                event_type TEXT NOT NULL,
                details TEXT NOT NULL
            )''')
            db.execute('CREATE INDEX IF NOT EXISTS idx_execution_operation ON execution_events(operation_id, id)')

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    def append(self, operation_id, event_type, details=None):
        if not operation_id or not operation_id.strip():
            raise ValueError('operation_id required')
        if not event_type or not event_type.strip():
            raise ValueError('event_type required')
        payload = json.dumps(details or {}, sort_keys=True)
        with self._connect() as db:
            cursor = db.execute(
                'INSERT INTO execution_events(operation_id, recorded_at, event_type, details) VALUES (?, ?, ?, ?)',
                (operation_id, datetime.now(timezone.utc).isoformat(), event_type, payload),
            )
            return cursor.lastrowid

    def list_events(self, operation_id):
        with self._connect() as db:
            rows = db.execute('SELECT id, operation_id, recorded_at, event_type, details FROM execution_events WHERE operation_id=? ORDER BY id', (operation_id,)).fetchall()
            return [{**dict(row), 'details': json.loads(row['details'])} for row in rows]
