"""Offline tests for the command layer (no Instagram, no network)."""
from __future__ import annotations

import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests", "stubs"))

import cmds  # noqa: E402
from bot import Bot  # noqa: E402
from cmds.core import parse, safe_calc  # noqa: E402
from config import Config  # noqa: E402
from storage import Store  # noqa: E402


class FakeUser:
    def __init__(self, username: str):
        self.username = username


class FakeThread:
    def __init__(self, tid: str = "111", is_group: bool = True, users=()):
        self.id = tid
        self.is_group = is_group
        self.users = list(users)
        self.thread_title = "Test Group"


class FakeMsg:
    def __init__(self, uid: str, text: str, item_type: str = "text"):
        self.user_id = uid
        self.text = text
        self.item_type = item_type
        self.is_sent_by_viewer = False


class FakeClient:
    def __init__(self):
        self.sent = []

    def direct_send(self, text, thread_ids=None, **kw):
        self.sent.append((thread_ids, text))

    def direct_seen(self, tid, mid):
        return True

    def user_id_from_username(self, username):
        return 555000 + (abs(hash(username)) % 1000)


def make_bot(ai_key: str = "") -> Bot:
    cfg = Config()
    cfg.ai_api_key = ai_key
    cfg.reply_cooldown_seconds = 0
    cfg.send_delay_min = 0
    cfg.send_delay_max = 0
    cfg.admin_usernames = ["not._.ur._.rauf_"]

    bot = Bot.__new__(Bot)
    bot.cfg = cfg
    bot.store = Store(os.path.join(tempfile.mkdtemp(), "state.db"))
    bot.log = __import__("logging").getLogger("test")
    bot.cl = FakeClient()
    bot.me = "999"
    bot.started_at = time.time()
    bot.admin_usernames = list(cfg.admin_usernames)
    bot.admin_ids = {"777"}
    bot._last_send = 0
    bot._last_reply = {}
    bot._spam = {}
    bot._spam_warned = {}
    bot._cmd_times = {}
    bot.limits = __import__("limits").Limits(bot.store, bot.cfg)
    bot.replies = []

    def fake_send(tid, text, force=False):
        bot.replies.append(text)
        return True

    bot.send = fake_send  # type: ignore[assignment]
    return bot


def run_text(bot: Bot, text: str, uid: str = "777", name: str = "not._.ur._.rauf_", is_group: bool = True, reset: bool = True) -> list[str]:
    bot.replies = []
    if reset:
        bot._cmd_times.clear()
        bot._spam_warned.clear()
    thread = FakeThread(users=[FakeUser(name), FakeUser("rahul")])
    bot.handle_message(thread, "111", is_group, FakeMsg(uid, text), [])
    return list(bot.replies)


def expect(name: str, cond: bool, extra: str = "") -> bool:
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f" :: {extra}"))
    return cond


def main() -> int:
    cmds.load_all()
    ok = True

    ok &= expect("command count > 80", len(cmds.REGISTRY) > 80, str(len(cmds.REGISTRY)))

    cmd, arg = parse(".calc 2+2")
    ok &= expect("parse dot", (cmd, arg) == ("calc", "2+2"), f"{cmd}|{arg}")
    cmd, arg = parse("@rauf ping")
    ok &= expect("parse @rauf", (cmd, arg) == ("ping", ""), f"{cmd}|{arg}")
    ok &= expect("parse plain", parse("hello bhai") is None)

    ok &= expect("safe_calc", safe_calc("2+2*5") == "🧮 2+2*5 = 12", safe_calc("2+2*5"))
    ok &= expect("safe_calc blocks import", "allowed" in safe_calc("__import__('os')").lower() or "❌" in safe_calc("__import__('os')"))

    bot = make_bot()
    r = run_text(bot, ".help")
    ok &= expect("help replies", len(r) == 1 and "COMMANDS" in r[0], str(r)[:200])

    r = run_text(bot, ".calc 10*2")
    ok &= expect("calc", r and "= 20" in r[0], str(r))

    r = run_text(bot, ".ping")
    ok &= expect("ping", r and "Pong" in r[0], str(r))

    r = run_text(bot, ".8ball kya main pass hounga")
    ok &= expect("8ball", r and "🎱" in r[0], str(r))

    r = run_text(bot, ".daily")
    ok &= expect("daily", r and "coins" in r[0], str(r))
    r = run_text(bot, ".daily")
    ok &= expect("daily cooldown", r and "already" in r[0], str(r))

    r = run_text(bot, ".rank")
    ok &= expect("rank", r and "Level" in r[0], str(r))

    r = run_text(bot, ".warn @rahul gaali")
    ok &= expect("warn", r and "1/3" in r[0], str(r))
    r = run_text(bot, ".warnings @rahul")
    ok &= expect("warnings", r and "1/3" in r[0], str(r))
    r = run_text(bot, ".resetwarn @rahul")
    ok &= expect("resetwarn", r and "reset" in r[0], str(r))
    r = run_text(bot, ".warnings @rahul")
    ok &= expect("resetwarn works", r and "0/3" in r[0], str(r))

    r = run_text(bot, ".settings")
    ok &= expect("settings", r and "welcome: on" in r[0], str(r))

    r = run_text(bot, ".antilink on")
    ok &= expect("antilink on", r and "on" in r[-1], str(r))
    r = run_text(bot, "check https://spam.example.com")
    ok &= expect("antilink warns", r and "link mat bhejo" in r[0], str(r))

    r = run_text(bot, ".disable joke")
    ok &= expect("disable", r and "band" in r[0], str(r))
    r = run_text(bot, ".joke")
    ok &= expect("disabled blocks", r and "band hai" in r[0], str(r))
    r = run_text(bot, ".enable joke")
    ok &= expect("enable", r and "chalu" in r[0], str(r))
    r = run_text(bot, ".joke")
    ok &= expect("joke works again", r and "😂" in r[0], str(r))

    r = run_text(bot, "bc kya kar raha hai")
    ok &= expect("badword warn", r and "gaali mat do" in r[0], str(r))

    r = run_text(bot, ".todo add test", uid="501", name="rahul", is_group=False)
    ok &= expect("todo add", r and "Add" in r[0], str(r))
    r = run_text(bot, ".todo list", uid="501", name="rahul", is_group=False)
    ok &= expect("todo list", r and "test" in r[0], str(r))

    r = run_text(bot, ".afk nashta", uid="502", name="rahul", is_group=True)
    ok &= expect("afk", r and "AFK" in r[0], str(r))
    r = run_text(bot, ".afk", uid="502", name="rahul")
    ok &= expect("afk again", r and "AFK" in r[0], str(r))

    # ab back (self message clears afk)
    r = run_text(bot, ".back", uid="502", name="rahul")
    ok &= expect("back", r and ("wapas" in r[0].lower() or "Wapas" in r[0]), str(r))

    r = run_text(bot, ".off")
    ok &= expect("off", r and "band" in r[0], str(r))
    r = run_text(bot, ".on")
    ok &= expect("on", r and "chalu" in r[0], str(r))

    r = run_text(bot, ".unknowncmd test")
    ok &= expect("unknown falls to AI/canned", r and len(r) == 1, str(r))

    # owner-only guard
    r = run_text(bot, ".broadcast hello", uid="123", name="random_user")
    ok &= expect("broadcast owner only", r and "owner" in r[0].lower(), str(r))

    # per-thread admin guard
    r = run_text(bot, ".remove @rahul", uid="123", name="random_user")
    ok &= expect("remove admin only", r and "admin" in r[0].lower(), str(r))

    # help categories
    r = run_text(bot, ".help Fun")
    ok &= expect("help category", r and "8ball" in r[0] and "Economy" not in r[0], str(r))
    r = run_text(bot, ".help ai")
    ok &= expect("help category case-insensitive", r and "deepseek" in r[0], str(r))

    # reminder storage
    r = run_text(bot, ".remind 1m test reminder", uid="777", name="not._.ur._.rauf_", is_group=False)
    ok &= expect("remind", r and "Reminder set" in r[0], str(r))
    r = run_text(bot, ".reminderlist", uid="777", name="not._.ur._.rauf_", is_group=False)
    ok &= expect("reminderlist", r and "REMINDERS" in r[0], str(r))

    # games
    r = run_text(bot, ".mathquiz")
    ok &= expect("mathquiz starts", r and "= ?" in r[0], str(r))
    state = bot.store.get_json("game", "111", {}) or {}
    ans = state.get("ans", "")
    r = run_text(bot, ans or "0", uid="555", name="rahul")
    ok &= expect("mathquiz answer wins", r and "sahi jawab" in r[0].lower(), str(r))

    r = run_text(bot, ".hangman")
    ok &= expect("hangman starts", r and "Word:" in r[0], str(r))
    r = run_text(bot, ".guess e")
    ok &= expect("hangman guess", r and ("Word:" in r[0] or "jeet" in r[0]), str(r))
    run_text(bot, ".stopgame")

    r = run_text(bot, ".trivia")
    ok &= expect("trivia starts", r and "❓" in r[0], str(r))
    tstate = bot.store.get_json("game", "111", {}) or {}
    r = run_text(bot, tstate.get("ans", "x"), uid="556", name="rahul")
    ok &= expect("trivia answer wins", r and "sahi" in r[0].lower(), str(r))

    r = run_text(bot, ".limits")
    ok &= expect("limits", r and "dms" in r[0], str(r))

    # DM controls
    r = run_text(bot, ".dm off")
    ok &= expect("dm off", r and "off" in r[0].lower(), str(r))
    r = run_text(bot, "hello bot", uid="999", name="stranger", is_group=False)
    ok &= expect("dm off blocks reply", not r, str(r))
    r = run_text(bot, ".dm ignore @stranger")
    ok &= expect("dm ignore", r and "stranger" in r[0], str(r))
    r = run_text(bot, ".dm on")
    ok &= expect("dm on", r and "on" in r[0].lower(), str(r))
    r = run_text(bot, "hello bot", uid="999", name="stranger", is_group=False)
    ok &= expect("ignored user still blocked", not r, str(r))
    r = run_text(bot, "hello bot", uid="998", name="newguy", is_group=False)
    ok &= expect("other DM gets reply", r and len(r) >= 1, str(r))
    r = run_text(bot, ".dm unignore @stranger")
    ok &= expect("dm unignore", r and "stranger" in r[0], str(r))

    # command rate limit (6 per 10s)
    bot._cmd_times.clear()
    bot._spam_warned.clear()
    seen = []
    for i in range(8):
        seen += run_text(bot, ".ping", uid="888", name="spammer", reset=False)
    ok &= expect("rate limit kicks in", any("dheere" in x for x in seen), str(seen))

    print("\nRESULT:", "ALL PASS" if ok else "SOME FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
