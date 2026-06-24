import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from core.variable import Variable

DB_PATH = Path(__file__).parent.parent / "data" / "test.db"

class DataRecorder:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn: Optional[sqlite3.Connection] = None
        self._buf: list = []
        self._session_id: Optional[int] = None

    def open(self):
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._create_tables()

    def _create_tables(self):
        self._conn.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            start_time TEXT,
            end_time TEXT,
            duration_target INTEGER
        );
        CREATE TABLE IF NOT EXISTS variables (
            id TEXT PRIMARY KEY,
            name TEXT,
            config_json TEXT
        );
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER,
            var_id TEXT,
            timestamp TEXT,
            value REAL
        );
        CREATE TABLE IF NOT EXISTS alarms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER,
            var_id TEXT,
            timestamp TEXT,
            value REAL,
            threshold_type TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_records_var_time ON records(var_id, timestamp);
        CREATE INDEX IF NOT EXISTS idx_alarms_session ON alarms(session_id);
        """)
        self._conn.commit()

    def start_session(self, duration_target: int) -> int:
        cur = self._conn.execute(
            "INSERT INTO sessions(start_time, duration_target) VALUES(?,?)",
            (datetime.now().isoformat(), duration_target)
        )
        self._conn.commit()
        self._session_id = cur.lastrowid
        return self._session_id

    def end_session(self):
        if self._session_id:
            # flush any buffered records before closing session
            self._flush()
            self._conn.execute(
                "UPDATE sessions SET end_time=? WHERE id=?",
                (datetime.now().isoformat(), self._session_id)
            )
            self._conn.commit()

    def save_variables(self, variables: List[Variable]):
        self._conn.executemany(
            "INSERT OR REPLACE INTO variables VALUES(?,?,?)",
            [(v.id, v.name, v.to_json()) for v in variables]
        )
        self._conn.commit()

    def record(self, var_id: str, value: float):
        self._buf.append((self._session_id, var_id,
                          datetime.now().isoformat(), value))
        if len(self._buf) >= 10:
            self._flush()

    def record_alarm(self, var_id: str, value: float, threshold_type: str):
        self._conn.execute(
            "INSERT INTO alarms(session_id,var_id,timestamp,value,threshold_type) VALUES(?,?,?,?,?)",
            (self._session_id, var_id, datetime.now().isoformat(), value, threshold_type)
        )
        self._conn.commit()

    def _flush(self):
        if self._buf:
            self._conn.executemany(
                "INSERT INTO records(session_id,var_id,timestamp,value) VALUES(?,?,?,?)",
                self._buf
            )
            self._conn.commit()
            self._buf.clear()

    def query_records(self, var_id: str, start: str, end: str):
        cur = self._conn.execute(
            "SELECT timestamp, value FROM records WHERE var_id=? AND timestamp BETWEEN ? AND ? ORDER BY timestamp",
            (var_id, start, end)
        )
        return cur.fetchall()

    def query_sessions(self):
        cur = self._conn.execute(
            "SELECT id, start_time, end_time, duration_target FROM sessions ORDER BY id DESC"
        )
        return cur.fetchall()

    def close(self):
        self._flush()
        if self._conn:
            self._conn.close()
