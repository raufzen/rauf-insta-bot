"""Tiny SQLite store: thread cursor + dedupe + settings/economy/notes KV."""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from dataclasses import dataclass
from typing import Any


@dataclass
class ThreadState:
    thread_id: str
    last_ts: float
    paused: bool


class Store:
    def __init__(self, path: str):
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS thread_state ("
            " thread_id TEXT PRIMARY KEY,"
            " last_ts REAL NOT NULL,"
            " paused INTEGER NOT NULL DEFAULT 0)"
        )
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS handled (msg_id TEXT PRIMARY KEY, ts REAL NOT NULL)"
        )
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS kv (ns TEXT NOT NULL, k TEXT NOT NULL,"
            " v TEXT NOT NULL, ts REAL NOT NULL, PRIMARY KEY (ns, k))"
        )
        self._db.commit()

    # ---- thread cursor -------------------------------------------------
    def thread(self, thread_id: str) -> ThreadState | None:
        with self._lock:
            row = self._db.execute(
                "SELECT thread_id, last_ts, paused FROM thread_state WHERE thread_id=?",
                (thread_id,),
            ).fetchone()
        if not row:
            return None
        return ThreadState(row[0], row[1], bool(row[2]))

    def set_thread(self, thread_id: str, last_ts: float) -> None:
        with self._lock:
            self._db.execute(
                "INSERT INTO thread_state(thread_id, last_ts) VALUES(?,?)"
                " ON CONFLICT(thread_id) DO UPDATE SET last_ts=excluded.last_ts",
                (thread_id, last_ts),
            )
            self._db.commit()

    def set_paused(self, thread_id: str, paused: bool) -> None:
        with self._lock:
            self._db.execute(
                "INSERT INTO thread_state(thread_id, last_ts, paused) VALUES(?,?,?)"
                " ON CONFLICT(thread_id) DO UPDATE SET paused=excluded.paused",
                (thread_id, time.time(), 1 if paused else 0),
            )
            self._db.commit()

    def is_paused(self, thread_id: str) -> bool:
        st = self.thread(thread_id)
        return bool(st and st.paused)

    # ---- dedupe --------------------------------------------------------
    def claim(self, msg_id: str) -> bool:
        """True the first time this message id is seen."""
        if not msg_id:
            return False
        with self._lock:
            try:
                self._db.execute(
                    "INSERT INTO handled(msg_id, ts) VALUES(?,?)", (msg_id, time.time())
                )
                self._db.commit()
                return True
            except sqlite3.IntegrityError:
                return False

    # ---- generic key/value --------------------------------------------
    def get(self, ns: str, key: str, default: str | None = None) -> str | None:
        with self._lock:
            row = self._db.execute(
                "SELECT v FROM kv WHERE ns=? AND k=?", (ns, key)
            ).fetchone()
        return row[0] if row else default

    def set(self, ns: str, key: str, value: str) -> None:
        with self._lock:
            self._db.execute(
                "INSERT INTO kv(ns,k,v,ts) VALUES(?,?,?,?)"
                " ON CONFLICT(ns,k) DO UPDATE SET v=excluded.v, ts=excluded.ts",
                (ns, key, value, time.time()),
            )
            self._db.commit()

    def delete(self, ns: str, key: str) -> None:
        with self._lock:
            self._db.execute("DELETE FROM kv WHERE ns=? AND k=?", (ns, key))
            self._db.commit()

    def items(self, ns: str) -> list[tuple[str, str]]:
        with self._lock:
            rows = self._db.execute(
                "SELECT k, v FROM kv WHERE ns=?", (ns,)
            ).fetchall()
        return [(r[0], r[1]) for r in rows]

    def count(self, ns: str) -> int:
        with self._lock:
            row = self._db.execute("SELECT COUNT(*) FROM kv WHERE ns=?", (ns,)).fetchone()
        return int(row[0]) if row else 0

    # ---- JSON helpers ---------------------------------------------------
    def get_json(self, ns: str, key: str, default: Any = None) -> Any:
        raw = self.get(ns, key)
        if raw is None:
            return default
        try:
            return json.loads(raw)
        except Exception:
            return default

    def set_json(self, ns: str, key: str, value: Any) -> None:
        self.set(ns, key, json.dumps(value, ensure_ascii=False))

    def cleanup(self, days: int = 7) -> None:
        cutoff = time.time() - days * 86400
        with self._lock:
            self._db.execute("DELETE FROM handled WHERE ts < ?", (cutoff,))
            self._db.commit()
