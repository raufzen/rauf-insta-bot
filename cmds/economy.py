"""Economy + XP system (offline, SQLite backed)."""
from __future__ import annotations

import random
import time

from .core import Context, level_for, register

ECO = "eco"
DAILY_COINS = 250
DAILY_SECONDS = 24 * 3600
XP_COOLDOWN = 60


def _get(store, uid: str) -> dict:
    data = store.get_json(ECO, uid, {}) or {}
    data.setdefault("xp", 0)
    data.setdefault("coins", 0)
    data.setdefault("name", "")
    data.setdefault("last_daily", 0)
    data.setdefault("last_xp", 0)
    return data


def _save(store, uid: str, data: dict) -> None:
    data["name"] = data.get("name") or ""
    store.set_json(ECO, uid, data)


def award_xp(store, uid: str, name: str = "") -> tuple[int, int]:
    """Returns (xp_added, new_level). Adds XP at most once a minute per user."""
    if not uid:
        return 0, 1
    data = _get(store, uid)
    if name:
        data["name"] = name
    now = time.time()
    before = level_for(data["xp"])
    if now - float(data.get("last_xp", 0)) < XP_COOLDOWN:
        _save(store, uid, data)
        return 0, before
    gained = random.randint(4, 12)
    data["xp"] += gained
    data["last_xp"] = now
    if random.random() < 0.25:
        data["coins"] += gained
    _save(store, uid, data)
    after = level_for(data["xp"])
    return gained, after


def _target(ctx: Context) -> tuple[str, str]:
    arg = (ctx.args() or [""])[0].lstrip("@")
    if not arg:
        return ctx.username, ctx.user_id
    if arg.isdigit():
        return arg, arg
    try:
        return arg, str(ctx.cl.user_id_from_username(arg))
    except Exception:
        return arg, ""


@register("rank", "Economy", "aapki rank aur XP", usage=".rank [@user]", aliases=["level", "xp"])
def cmd_rank(ctx: Context):
    name, uid = _target(ctx)
    if not uid:
        return f"@{name} ka data nahi mila."
    data = _get(ctx.store, uid)
    lvl = level_for(data["xp"])
    return (
        f"🏅 @{name}\n"
        f"Level: {lvl}\n"
        f"XP: {data['xp']}\n"
        f"Coins: {data['coins']}"
    )


@register("top", "Economy", "leaderboard", aliases=["leaderboard", "topmembers"])
def cmd_top(ctx: Context):
    rows = []
    for k, v in ctx.store.items(ECO):
        try:
            import json

            d = json.loads(v)
        except Exception:
            continue
        rows.append((k, d.get("name") or k, int(d.get("xp", 0)), int(d.get("coins", 0))))
    if not rows:
        return "Abhi koi data nahi. Chat karo, XP milega."
    rows.sort(key=lambda r: r[2], reverse=True)
    lines = ["🏆 TOP 10 (XP)"]
    for i, (uid, name, xp, coins) in enumerate(rows[:10], 1):
        lines.append(f"{i}. @{name} — Lvl {level_for(xp)} ({xp} XP)")
    return "\n".join(lines)


@register("daily", "Economy", "roz ke coins lo")
def cmd_daily(ctx: Context):
    uid = ctx.user_id
    data = _get(ctx.store, uid)
    data["name"] = ctx.username
    now = time.time()
    wait = DAILY_SECONDS - (now - float(data.get("last_daily", 0)))
    if wait > 0:
        h = int(wait // 3600)
        m = int((wait % 3600) // 60)
        return f"⏳ Aaj ka daily already liya. Agla {h}h {m}m baad."
    data["coins"] += DAILY_COINS
    data["last_daily"] = now
    _save(ctx.store, uid, data)
    return f"💰 +{DAILY_COINS} coins! Total: {data['coins']}"


@register("wallet", "Economy", "apne coins dekho", aliases=["balance", "coins"])
def cmd_wallet(ctx: Context):
    name, uid = _target(ctx)
    if not uid:
        return f"@{name} ka data nahi mila."
    data = _get(ctx.store, uid)
    return f"👛 @{name}: {data['coins']} coins | {data['xp']} XP"


@register("slots", "Economy", "coins lagao, jeeto", usage=".slots <bet>")
def cmd_slots(ctx: Context):
    uid = ctx.user_id
    data = _get(ctx.store, uid)
    data["name"] = ctx.username
    bet = ctx.arg.strip()
    if not (bet.isdigit() and int(bet) > 0):
        return "Usage: .slots <bet> (e.g. .slots 50)"
    bet = int(bet)
    if bet > data["coins"]:
        return f"❌ Aapke paas sirf {data['coins']} coins hain."
    symbols = ["🍒", "🍋", "🔔", "⭐", "💎"]
    reels = [random.choice(symbols) for _ in range(3)]
    data["coins"] -= bet
    if reels[0] == reels[1] == reels[2]:
        win = bet * (10 if reels[0] == "💎" else 5)
        data["coins"] += win
        result = f"🎉 JACKPOT! +{win} coins"
    elif len(set(reels)) == 2:
        win = bet * 2
        data["coins"] += win
        result = f"✨ Do match! +{win} coins"
    else:
        result = f"😅 Koi match nahi. -{bet} coins"
    _save(ctx.store, uid, data)
    return " ".join(reels) + "\n" + result + f"\nBalance: {data['coins']}"


@register("give", "Economy", "kisi ko coins do", usage=".give @user <coins>")
def cmd_give(ctx: Context):
    parts = ctx.args()
    if len(parts) < 2 or not parts[1].isdigit():
        return "Usage: .give @user <coins>"
    name, uid = _target(ctx)
    amount = int(parts[1])
    if not uid or uid == ctx.user_id:
        return "Valid user do."
    if amount <= 0:
        return "Amount 0 se bada hona chahiye."
    sender = _get(ctx.store, ctx.user_id)
    sender["name"] = ctx.username
    if sender["coins"] < amount:
        return f"❌ Aapke paas sirf {sender['coins']} coins hain."
    receiver = _get(ctx.store, uid)
    receiver["name"] = name
    sender["coins"] -= amount
    receiver["coins"] += amount
    _save(ctx.store, ctx.user_id, sender)
    _save(ctx.store, uid, receiver)
    return f"💸 @{name} ko {amount} coins bheje. Balance: {sender['coins']}"


@register("richlist", "Economy", "sabse ameer log")
def cmd_richlist(ctx: Context):
    rows = []
    for k, v in ctx.store.items(ECO):
        try:
            import json

            d = json.loads(v)
        except Exception:
            continue
        rows.append((d.get("name") or k, int(d.get("coins", 0))))
    if not rows:
        return "Abhi koi data nahi."
    rows.sort(key=lambda r: r[1], reverse=True)
    lines = ["💰 RICH LIST"]
    for i, (name, coins) in enumerate(rows[:10], 1):
        lines.append(f"{i}. @{name} — {coins} coins")
    return "\n".join(lines)
