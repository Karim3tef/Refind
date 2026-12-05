# Sample users (2 students + 1 admin), posts and requests for the demo — Owner: Database
# Database class: all SQL, parameterised queries only

import sqlite3
from pathlib import Path

HERE = Path(__file__).parent
DB_FILE = HERE / "refind.db"
SCHEMA_FILE = HERE / "schema.sql"


class Database:
    """The ONLY class that runs SQL in the whole project."""

    def __init__(self, path=DB_FILE):
        self.path = path

    def _connect(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_db(self):
        """Create all tables by running schema.sql."""
        conn = self._connect()
        try:
            with conn:
                conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
        finally:
            conn.close()
    def query(self, sql, params=()):
        """SELECT: returns a list of dicts."""
        conn = self._connect()
        try:
            return [dict(row) for row in conn.execute(sql, params).fetchall()]
        finally:
            conn.close()

    def execute(self, sql, params=()):
        """INSERT / UPDATE / DELETE: returns the new row id."""
        conn = self._connect()
        try:
            with conn:
                return conn.execute(sql, params).lastrowid
        finally:
            conn.close()
            