"""SQLite order store for a local demo. Each mutation is one atomic transaction."""
import json
import sqlite3
from pathlib import Path


class ConflictError(Exception):
    pass


class IdempotencyConflict(Exception):
    pass


class OrderStore:
    def __init__(self, path='agent_rescue.sqlite3'):
        self.path = str(path)
        self.initialize()

    def connect(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA busy_timeout=10000')
        return conn

    def initialize(self):
        with self.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, address TEXT NOT NULL, version INTEGER NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS operations (key TEXT PRIMARY KEY, order_id TEXT NOT NULL, address TEXT NOT NULL, expected_version INTEGER NOT NULL, result TEXT NOT NULL)')
            db.execute('INSERT OR IGNORE INTO orders VALUES (?, ?, ?)', ('1234', 'Warsaw', 1))

    def read(self, order_id):
        with self.connect() as db:
            row = db.execute('SELECT id, address, version FROM orders WHERE id=?', (order_id,)).fetchone()
            return dict(row) if row else None

    def update(self, order_id, address, expected_version, operation_key):
        if not operation_key or not operation_key.strip():
            raise ValueError('operation_key required')
        if not address or not address.strip():
            raise ValueError('address required')
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            previous = db.execute('SELECT * FROM operations WHERE key=?', (operation_key,)).fetchone()
            if previous:
                if (previous['order_id'], previous['address'], previous['expected_version']) != (order_id, address, expected_version):
                    raise IdempotencyConflict('operation key reused with different parameters')
                return json.loads(previous['result'])
            current = db.execute('SELECT version FROM orders WHERE id=?', (order_id,)).fetchone()
            if current is None:
                result = {'status': 'not_found'}
            elif current['version'] != expected_version:
                result = {'status': 'conflict'}
            else:
                db.execute('UPDATE orders SET address=?, version=version+1 WHERE id=?', (address, order_id))
                result = {'status': 'updated', 'version': expected_version + 1}
            db.execute('INSERT INTO operations VALUES (?, ?, ?, ?, ?)', (operation_key, order_id, address, expected_version, json.dumps(result)))
            return result
