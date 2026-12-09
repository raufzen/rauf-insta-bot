"""Daily action limits + rate-limit cooldown (from the hardened bot)."""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30), "IST")


class Limits:
    """Counts actions per day in SQLite so restarts don't reset usage."""

    def __init__(self, store, cfg):
        self.store = store
        self.cfg = cfg
        self._toolate_until = 0.0

    @staticmethod
    def _day() -> str:
        return datetime.now(IST).strftime("%Y-%m-%d")

    def _key(self, action: str) -> str:
        return f"{action}:{self._day()}"

    def cap(self, action: str) -> int | None:
        return {
            "dms": int(self.cfg.limit_dms),
            "downloads": int(self.cfg.limit_downloads),
        }.get(action)

    def used(self, action: str) -> int:
        try:
            return int(self.store.get("limits", self._key(action), "0") or 0)
        except Exception:
            return 0

    def check(self, action: str, n: int = 1) -> bool:
        cap = self.cap(action)
        if cap is None:
            return True
        return self.used(action) + n <= cap

    def bump(self, action: str, n: int = 1) -> None:
        self.store.set("limits", self._key(action), str(self.used(action) + n))

    def remaining(self, action: str) -> int | None:
        cap = self.cap(action)
        if cap is None:
            return None
        return max(0, cap - self.used(action))

    def snapshot(self) -> dict:
        out = {}
        for action in ("dms", "downloads"):
            out[action] = {
                "used": self.used(action),
                "cap": self.cap(action),
                "left": self.remaining(action),
            }
        return out

    # ---- cooldown when Instagram asks to slow down ---------------------
    def trigger_cooldown(self, minutes: int | None = None) -> None:
        minutes = minutes or int(self.cfg.cooldown_minutes)
        self._toolate_until = time.time() + minutes * 60

    def cooldown_left(self) -> int:
        return max(0, int(self._toolate_until - time.time()))

    def in_cooldown(self) -> bool:
        return self.cooldown_left() > 0
