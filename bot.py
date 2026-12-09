#!/usr/bin/env python3
"""
Instagram group bot (24x7 Python version) — instagrapi 3.x

What it does (every POLL_SECONDS):
  * new group message -> short Hinglish reply (AI if AI_API_KEY is set, else canned)
  * someone added/joined  -> welcome message
  * someone removed/left  -> goodbye message
  * "rules kya hai"       -> posts the group rules
  * bad word / link / spam -> warning (auto-remove optional, off by default)
  * ".help" or "@rauf help" -> 95 commands (group, fun, economy, tools, AI)
  * remind/todo/afk, XP + coins, warnings, per-group settings

Run:  python bot.py            (forever)
      python bot.py --once     (one poll, useful for cron)
      python bot.py --check    (validate login + config, then exit)
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import logging
import os
import random
import re
import struct
import sys
import time

from instagrapi import Client
from instagrapi.exceptions import (
    ChallengeRequired,
    LoginRequired,
    PleaseWaitFewMinutes,
    RateLimitError,
)

import ai
import cmds
import config
import messages
from cmds.core import human_delta
from limits import Limits
from storage import Store

log = logging.getLogger("instabot")

CMD_RE = re.compile(r"@rauf\b", re.I)
RULES_ASK_RE = re.compile(r"rules\s*kya\s*(hai|h)\b|rules\s*bhej", re.I)


def totp_code(secret: str, digits: int = 6, period: int = 30) -> str:
    """TOTP code from an authenticator secret (no external deps)."""
    s = re.sub(r"[\s-]", "", secret or "").upper()
    if not s:
        return ""
    pad = "=" * ((8 - len(s) % 8) % 8)
    key = base64.b32decode(s + pad)
    counter = int(time.time()) // period
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code = (struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF) % (10 ** digits)
    return str(code).zfill(digits)


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-7s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler(sys.stdout)],
    )
    logging.getLogger("instagrapi").setLevel(logging.WARNING)


class Bot:
    def __init__(self, cfg: config.Config):
        self.cfg = cfg
        self.store = Store(cfg.state_path)
        self.log = log
        self.started_at = time.time()
        self.admin_usernames = list(cfg.admin_usernames)
        self.cl = Client(
            delay_range=[1, 3],
            proxy=cfg.proxy or None,
            request_timeout=15,
        )
        self._last_send = 0.0
        self._last_reply: dict[str, float] = {}
        self._spam: dict[tuple[str, str], list[float]] = {}
        self._spam_warned: dict[tuple[str, str], float] = {}
        self._cmd_times: dict[tuple[str, str], list[float]] = {}
        self.admin_ids: set[str] = set()
        self.limits = Limits(self.store, cfg)
        cmds.load_all()

        self._login()

    # ------------------------------------------------------------------
    def _login(self) -> None:
        path = self.cfg.session_file
        if path and os.path.exists(path):
            try:
                self.cl.load_settings(path)
                self.cl.get_timeline_feed()
                log.info("Session file se login OK (%s)", path)
                self.me = str(self.cl.user_id)
                log.info("Logged in as @%s (id %s)", self.cl.username or "?", self.me)
                return
            except Exception as e:
                log.warning("session file kaam nahi aayi (%s) — dobara login", e)

        if self.cfg.session_id:
            log.info("Logging in with session id...")
            self.cl.login_by_sessionid(self.cfg.session_id)
        elif self.cfg.username and self.cfg.password:
            log.info("Logging in as %s ...", self.cfg.username)
            code = totp_code(self.cfg.two_factor_secret)
            if code:
                self.cl.login(self.cfg.username, self.cfg.password, verification_code=code)
            else:
                self.cl.login(self.cfg.username, self.cfg.password)
        else:
            raise SystemExit(
                "IG_SESSION_ID (ya IG_USERNAME + IG_PASSWORD) .env me set karo."
            )

        self.me = str(self.cl.user_id)
        log.info("Logged in as @%s (id %s)", self.cl.username or "?", self.me)
        try:
            self.cl.dump_settings(path)
            log.info("Session save: %s", path)
        except Exception as e:
            log.warning("session save failed: %s", e)

    # ------------------------------------------------------------------
    def run_forever(self) -> None:
        while True:
            started = time.time()
            try:
                self.check_reminders()
                self.poll_once()
            except PleaseWaitFewMinutes as e:
                mins = int(self.cfg.cooldown_minutes)
                self.limits.trigger_cooldown(mins)
                log.warning("Instagram ne rukne ko kaha (%s). %d min cooldown.", e, mins)
                time.sleep(mins * 60)
                continue
            except RateLimitError:
                mins = int(self.cfg.cooldown_minutes)
                self.limits.trigger_cooldown(mins)
                log.warning("Rate limited. %d min cooldown.", mins)
                time.sleep(mins * 60)
                continue
            except LoginRequired:
                log.error("Session expire ho gaya! Naya IG_SESSION_ID daalo.")
                raise SystemExit(2)
            except ChallengeRequired:
                log.error(
                    "Instagram challenge maang raha hai. Browser me login karke naya session id lo."
                )
                raise SystemExit(3)
            except Exception:
                log.exception("poll failed")

            elapsed = time.time() - started
            wait = max(5, self.cfg.poll_seconds - elapsed) + random.uniform(0, 3)
            time.sleep(wait)

    # ------------------------------------------------------------------
    def poll_once(self) -> None:
        threads = self.cl.direct_threads(
            amount=self.cfg.max_threads, thread_message_limit=10
        )
        log.debug("threads: %d", len(threads))
        handled = 0
        for thread in threads:
            if handled >= self.cfg.max_messages_per_poll:
                break
            try:
                handled += self.process_thread(thread)
            except (LoginRequired, RateLimitError, PleaseWaitFewMinutes):
                raise
            except Exception:
                log.exception("thread %s failed", getattr(thread, "id", "?"))
        if handled:
            log.info("handled %d message(s)", handled)

    def process_thread(self, thread) -> int:
        tid = str(thread.id)
        is_group = bool(getattr(thread, "is_group", False))
        if is_group and not self.cfg.handle_groups:
            return 0
        if not is_group and not self.cfg.handle_dms:
            return 0

        msgs = list(getattr(thread, "messages", None) or [])
        if not msgs:
            try:
                msgs = self.cl.direct_messages(tid, amount=15)
            except Exception:
                return 0
        if not msgs:
            return 0

        newest = max(m.timestamp for m in msgs)
        state = self.store.thread(tid)

        if state is None:
            # First time we see this chat: remember where we are, don't answer history.
            self.store.set_thread(tid, newest.timestamp())
            log.info("baseline set for %s (%s)", tid, self.thread_name(thread))
            return 0

        fresh = [m for m in msgs if m.timestamp.timestamp() > state.last_ts + 0.001]
        fresh.sort(key=lambda m: m.timestamp)
        self.store.set_thread(tid, newest.timestamp())

        if state.paused or not fresh:
            return 0

        count = 0
        for m in fresh:
            if not self.store.claim(str(getattr(m, "id", ""))):
                continue
            try:
                if self.handle_message(thread, tid, is_group, m, msgs):
                    count += 1
            except (LoginRequired, RateLimitError, PleaseWaitFewMinutes):
                raise
            except Exception:
                log.exception("message handling failed")
        return count

    # ------------------------------------------------------------------
    def handle_message(self, thread, tid: str, is_group: bool, m, msgs) -> bool:
        if self.is_mine(m):
            return False

        raw = messages.action_text(m)
        item_type = getattr(m, "item_type", "") or ""
        text = (getattr(m, "text", "") or "").strip()

        if item_type == "action_log" or (not text and raw):
            return self.on_action_log(tid, raw)
        if not text:
            return False

        ctx = self.make_ctx(thread, tid, is_group, m, text)

        # DM controls: ignore list + global on/off (owner commands DM me bhi chalte hain)
        if not is_group:
            if self.dm_ignored(ctx):
                log.info("DM ignore -> @%s", ctx.username)
                return False
            if not self.dm_enabled() and not ctx.is_admin:
                log.info("DM auto-reply off -> skip @%s", ctx.username)
                return False

        if self.cfg.auto_read:
            try:
                self.cl.direct_seen(tid, str(getattr(m, "id", "")))
            except Exception:
                pass

        # group game answers (mathquiz / hangman) — commands se pehle
        if is_group:
            try:
                answer = cmds.games.check_answer(ctx)
            except Exception:
                answer = None
            if answer:
                return self.send(tid, answer, force=True)

        # XP (max once a minute per user)
        try:
            gained, level = cmds.economy.award_xp(self.store, ctx.user_id, ctx.username)
            if gained and level > 1 and is_group:
                self.send(tid, f"🎉 @{ctx.username} ab Level {level} pe hai!", force=False)
        except Exception:
            pass

        # AFK: sender ka afk clear karo (chup-chaap)
        had_afk = bool(self.store.get_json("afk", ctx.user_id, None))
        if had_afk:
            self.store.delete("afk", ctx.user_id)

        parsed = cmds.parse(text)
        if parsed is not None:
            if not self.command_allowed(ctx):
                return True
            ctx.cmd, ctx.arg = parsed
            status = cmds.dispatch(ctx)
            if status == "empty":
                return False
            if status in ("ok", "denied", "disabled") or status.startswith("error"):
                return True
            # unknown command -> normal chat/AI reply neeche

        if had_afk:
            self.send(tid, f"👋 @{ctx.username} wapas aa gaya!", force=True)
            return True

        # koi AFK user ko tag kare to batao
        if self.afk_mention(ctx):
            return True

        if self.moderate(ctx):
            return True

        if RULES_ASK_RE.search(text):
            settings = cmds.get_settings(ctx)
            if settings.get("rules"):
                rules = (settings.get("rules_text") or "").strip()
                if rules:
                    return self.send(tid, "📌 GROUP RULES\n" + rules)
                return self.send(tid, messages.RULES_TEXT)

        answer = ai.reply(self.cfg, self.history(msgs), text) or messages.canned_reply(text)
        return self.send(tid, answer)

    # ------------------------------------------------------------------
    def make_ctx(self, thread, tid: str, is_group: bool, m, text: str) -> cmds.Context:
        uid = str(getattr(m, "user_id", ""))
        uname = self.sender_name(m)
        low = uname.lower().lstrip("@")
        admin_names = [a.lower() for a in (self.admin_usernames or [])]
        is_admin = uid in self.admin_ids or low in admin_names
        is_owner = low in admin_names or uid == self.me
        return cmds.Context(
            bot=self,
            thread=thread,
            tid=tid,
            is_group=is_group,
            msg=m,
            text=text,
            cmd="",
            arg="",
            user_id=uid,
            username=uname,
            name=uname,
            is_admin=is_admin,
            is_owner=is_owner,
        )

    # ------------------------------------------------------------------
    def moderate(self, ctx: cmds.Context) -> bool:
        """Badword / antilink / antispam. True = message handled."""
        text = ctx.text
        settings = cmds.get_settings(ctx)

        # custom + built-in bad words
        custom = [w for _k, w in self.store.items("badword")]
        hit_word = None
        if settings.get("badword") and (messages.has_bad_word(text) or any(
            re.search(r"(?<![a-z0-9])" + re.escape(w.lower()) + r"(?![a-z0-9])", text.lower())
            for w in custom
        )):
            hit_word = "badword"

        if hit_word:
            count = cmds.add_warning(self.store, ctx.tid, ctx.user_id, "badword")
            limit = cmds.warn_limit(self.store, ctx.tid)
            if ctx.is_group and count >= limit and self.cfg.remove_on_badword:
                try:
                    self._remove_user(ctx.tid, ctx.user_id)
                    self.store.delete("warn", f"{ctx.tid}:{ctx.user_id}")
                    self.send(ctx.tid, f"🚫 @{ctx.username} ko remove kar diya (bad words, {count}/{limit}).", force=True)
                    return True
                except Exception:
                    log.warning("auto-remove failed for %s", ctx.username)
            self.send(
                ctx.tid,
                f"⚠️ @{ctx.username}, gaali mat do. Warning {count}/{limit}.",
                force=True,
            )
            return True

        if settings.get("antilink") and ctx.is_group and cmds.moderation.LINK_RE.search(text):
            count = cmds.add_warning(self.store, ctx.tid, ctx.user_id, "antilink")
            limit = cmds.warn_limit(self.store, ctx.tid)
            self.send(
                ctx.tid,
                f"🔗 @{ctx.username}, link mat bhejo. Warning {count}/{limit}.",
                force=True,
            )
            return True

        if settings.get("antispam") and ctx.is_group:
            key = (ctx.tid, ctx.user_id)
            now = time.time()
            stamps = [t for t in self._spam.get(key, []) if now - t < 10]
            stamps.append(now)
            self._spam[key] = stamps
            if len(stamps) >= 7 and now - self._spam_warned.get(key, 0) > 60:
                self._spam_warned[key] = now
                self.send(ctx.tid, f"🐢 @{ctx.username}, thoda slow! Spam mat karo.", force=True)
                return True
        return False

    # ------------------------------------------------------------------
    def command_allowed(self, ctx: cmds.Context) -> bool:
        """Max 6 commands per 10s per user per chat (spam protection)."""
        key = (ctx.tid, ctx.user_id)
        now = time.time()
        stamps = [t for t in self._cmd_times.get(key, []) if now - t < 10]
        if len(stamps) >= 6:
            if now - self._spam_warned.get(key, 0) > 60:
                self._spam_warned[key] = now
                self.send(ctx.tid, f"🐢 @{ctx.username}, commands thoda dheere bhejo.", force=True)
            return False
        stamps.append(now)
        self._cmd_times[key] = stamps
        return True

    # ------------------------------------------------------------------
    def afk_mention(self, ctx: cmds.Context) -> bool:
        if not ctx.is_group:
            return False
        low = ctx.text.lower()
        for key, raw in self.store.items("afk"):
            data = self.store.get_json("afk", key, {}) or {}
            name = str(data.get("name", "")).lstrip("@").lower()
            if not name or key == ctx.user_id:
                continue
            if ("@" + name) in low or re.search(r"(?<![a-z0-9])" + re.escape(name) + r"(?![a-z0-9])", low):
                left = time.time() - float(data.get("at", time.time()))
                self.send(
                    ctx.tid,
                    f"😴 @{name} abhi AFK hai — {data.get('reason', 'busy')} "
                    f"({human_delta(left)} se).",
                    force=True,
                )
                return True
        return False

    # ------------------------------------------------------------------
    def check_reminders(self) -> None:
        now = time.time()
        for uid, raw in self.store.items("reminders"):
            try:
                data = self.store.get_json("reminders", uid, []) or []
            except Exception:
                continue
            due = [r for r in data if float(r.get("at", 0)) <= now]
            if not due:
                continue
            left = [r for r in data if float(r.get("at", 0)) > now]
            self.store.set_json("reminders", uid, left)
            for r in due:
                tid = str(r.get("tid") or "")
                if not tid:
                    continue
                try:
                    self.send(tid, f"⏰ Reminder: {r.get('text', '')}", force=True)
                except Exception:
                    log.warning("reminder send failed for %s", tid)


    # ------------------------------------------------------------------
    def on_action_log(self, tid: str, raw: str) -> bool:
        parsed = messages.parse_membership(raw)
        if not parsed:
            if raw:
                log.debug("action_log ignored: %s", raw)
            return False
        action, name = parsed
        ctx = self._settings_ctx(tid)
        s = cmds.get_settings(ctx)
        if action == "welcome" and s.get("welcome"):
            text = (s.get("welcome_text") or "").strip() or messages.WELCOME_TEXT
            try:
                text = text.format(name=name)
            except Exception:
                text = text.replace("{name}", name)
            return self.send(tid, text)
        if action == "bye" and s.get("goodbye"):
            text = (s.get("goodbye_text") or "").strip() or messages.BYE_TEXT
            try:
                text = text.format(name=name)
            except Exception:
                text = text.replace("{name}", name)
            return self.send(tid, text)
        return False

    def _settings_ctx(self, tid: str) -> cmds.Context:
        """Minimal ctx for settings access (no message user)."""
        return cmds.Context(
            bot=self,
            thread=None,
            tid=tid,
            is_group=True,
            msg=None,
            text="",
            cmd="",
            arg="",
            user_id="",
            username="",
            name="",
            is_admin=False,
            is_owner=False,
        )

    # ------------------------------------------------------------------
    def remove_offender(self, tid: str, m) -> bool:
        uid = str(getattr(m, "user_id", ""))
        name = self.sender_name(m)
        try:
            self._remove_user(tid, uid)
            return self.send(tid, messages.REMOVED_TEXT.format(name=name))
        except Exception:
            log.exception("remove failed")
            return self.send(tid, messages.WARN_TEXT.format(name=name))

    def remove_by_username(self, tid: str, username: str) -> None:
        try:
            uid = str(self.cl.user_id_from_username(username))
            self._remove_user(tid, uid)
            self.send(tid, messages.REMOVED_TEXT.format(name=username))
        except Exception as e:
            log.warning("remove %s failed: %s", username, e)
            self.send(tid, "❌ @{} ko remove nahi kar paya.".format(username))

    def _remove_user(self, tid: str, uid: str) -> None:
        """Instagram endpoint for removing a member from a group thread."""
        endpoint = "direct_v2/threads/{}/remove_user/".format(tid)
        data = {"_uuid": self.cl.uuid, "user_id": str(uid)}
        try:
            res = self.cl.private_request(endpoint, data=data)
        except Exception:
            res = self.cl.private_request(endpoint, data=data, with_signature=False)
        if isinstance(res, dict) and res.get("status") not in (None, "ok"):
            raise RuntimeError("remove_user status: {}".format(res.get("status")))

    # ------------------------------------------------------------------
    def send(self, tid: str, text: str, force: bool = False) -> bool:
        if self.limits.in_cooldown():
            log.info("cooldown active (%ss) -> send skip", self.limits.cooldown_left())
            return False
        if not self.limits.check("dms"):
            log.warning("daily DM limit pura (%s)", self.limits.used("dms"))
            return False
        now = time.time()
        last = self._last_reply.get(tid, 0)
        if not force and now - last < self.cfg.reply_cooldown_seconds:
            log.info("cooldown (%ss) -> skip %s", int(now - last), tid)
            return False
        gap = random.uniform(self.cfg.send_delay_min, self.cfg.send_delay_max)
        if now - self._last_send < gap:
            time.sleep(gap - (now - self._last_send))
        self.cl.direct_send(text, thread_ids=[int(tid)])
        self.limits.bump("dms")
        self._last_send = time.time()
        self._last_reply[tid] = self._last_send
        log.info("sent -> %s: %s", tid, text.replace("\n", " ")[:100])
        return True

    # ------------------------------------------------------------------
    def send_media(self, tid: str, paths: list[str], caption: str = "") -> bool:
        """Send photos/videos/audio files to a chat."""
        if self.limits.in_cooldown():
            return False
        if not self.limits.check("downloads"):
            return False
        if not self.limits.check("dms"):
            return False
        if not paths:
            return False
        gap = random.uniform(self.cfg.send_delay_min, self.cfg.send_delay_max)
        now = time.time()
        if now - self._last_send < gap:
            time.sleep(gap - (now - self._last_send))
        self.cl.direct_send(caption or "", thread_ids=[int(tid)], paths=[str(p) for p in paths])
        self.limits.bump("downloads")
        self.limits.bump("dms")
        self._last_send = time.time()
        self._last_reply[tid] = self._last_send
        log.info("media -> %s: %d file(s)", tid, len(paths))
        return True

    # ------------------------------------------------------------------
    @staticmethod
    def history(msgs, limit: int = 8) -> list[dict]:
        out = []
        for m in list(reversed(msgs))[-limit:]:
            text = (getattr(m, "text", "") or "").strip()
            if not text:
                continue
            out.append({"me": bool(getattr(m, "is_sent_by_viewer", False)), "text": text})
        return out

    # ---- DM controls -------------------------------------------------
    def dm_enabled(self) -> bool:
        try:
            return (self.store.get("settings", "dm_enabled", "on") or "on").lower() != "off"
        except Exception:
            return True

    def dm_ignored(self, ctx) -> bool:
        uname = (ctx.username or "").lower().lstrip("@")
        if uname and uname in self.cfg.dm_ignore:
            return True
        if str(ctx.user_id) in self.cfg.dm_ignore:
            return True
        if uname and self.store.get("dmignore", uname, None) is not None:
            return True
        return False

    def is_mine(self, m) -> bool:
        if getattr(m, "is_sent_by_viewer", None) is True:
            return True
        return str(getattr(m, "user_id", "")) == self.me

    @staticmethod
    def thread_name(thread) -> str:
        return str(
            getattr(thread, "thread_title", None)
            or getattr(thread, "thread_id", None)
            or getattr(thread, "id", "?")
        )

    def sender_name(self, m) -> str:
        u = getattr(m, "user", None)
        if u is not None:
            return str(getattr(u, "username", "user"))
        return "bhai"


def main() -> None:
    setup_logging()
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="run a single poll then exit")
    ap.add_argument("--check", action="store_true", help="validate login and exit")
    args = ap.parse_args()

    cfg = config.load()
    log.info(
        "config: poll=%ss threads=%d dms=%s ai=%s",
        cfg.poll_seconds,
        cfg.max_threads,
        cfg.handle_dms,
        "on" if cfg.ai_api_key else "off",
    )
    bot = Bot(cfg)
    for name in cfg.admin_usernames:
        try:
            bot.admin_ids.add(str(bot.cl.user_id_from_username(name)))
            log.info("admin: @%s", name)
        except Exception as e:
            log.warning("admin @%s resolve nahi hua: %s", name, e)

    if args.check:
        log.info("OK - login valid.")
        return
    if args.once:
        bot.poll_once()
        return
    log.info("Bot start. Ctrl+C to stop.")
    bot.run_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log.info("stopped")
