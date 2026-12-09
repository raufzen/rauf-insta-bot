"""Moderation: warnings, antilink, antispam, badword management."""
from __future__ import annotations

import re
import time

from .core import Context, get_settings, register, save_settings

LINK_RE = re.compile(
    r"(https?://|www\.|instagram\.com/|t\.me/|wa\.me/|chat\.whatsapp\.com/|bit\.ly/|youtu\.be/)",
    re.I,
)

DEFAULT_WARN_LIMIT = 3


def warn_key(tid: str, uid: str) -> str:
    return f"{tid}:{uid}"


def add_warning(store, tid: str, uid: str, reason: str = "") -> int:
    key = warn_key(tid, uid)
    data = store.get_json("warn", key, {"count": 0}) or {"count": 0}
    count = int(data.get("count", 0)) + 1
    store.set_json("warn", key, {"count": count, "reason": reason[:200], "at": time.time()})
    return count


def get_warning(store, tid: str, uid: str) -> int:
    data = store.get_json("warn", warn_key(tid, uid), {"count": 0}) or {"count": 0}
    return int(data.get("count", 0))


def warn_limit(store, tid: str) -> int:
    data = store.get_json("warn", f"{tid}:__limit__", {"limit": DEFAULT_WARN_LIMIT}) or {}
    return int(data.get("limit", DEFAULT_WARN_LIMIT))


def resolve_target(ctx: Context) -> tuple[str, str]:
    """@username or user id from args -> (username, id_or_empty)."""
    arg = (ctx.arg.split() or [""])[0].strip().lstrip("@")
    if not arg:
        return "", ""
    if arg.isdigit():
        return "@" + arg, arg
    try:
        uid = str(ctx.cl.user_id_from_username(arg))
        return arg, uid
    except Exception:
        return arg, ""


@register("warn", "Moderation", "kisi ko warning do", usage=".warn @user [reason]", group_only=True, admin_only=True)
def cmd_warn(ctx: Context):
    name, uid = resolve_target(ctx)
    if not name:
        return "Usage: .warn @user [reason]"
    key_id = uid or name.lower()
    reason = ctx.arg.split(None, 1)[1] if len(ctx.arg.split(None, 1)) > 1 else ""
    count = add_warning(ctx.store, ctx.tid, key_id, reason)
    limit = warn_limit(ctx.store, ctx.tid)
    if count >= limit:
        try:
            if uid:
                ctx.bot._remove_user(ctx.tid, uid)
            left = f"\n🚫 {name} limit ({limit}) cross — remove kar diya."
        except Exception:
            left = f"\n⚠️ {name} ko remove nahi kar paya (admin rights?)."
        ctx.store.delete("warn", warn_key(ctx.tid, key_id))
        return f"⚠️ {name} ko warning #{count}/{limit}." + left
    return f"⚠️ {name} warning {count}/{limit}. Aage dhyaan rakho."


@register("warnings", "Moderation", "kisi ki warnings dekho", usage=".warnings @user", aliases=["warncount"])
def cmd_warnings(ctx: Context):
    name, uid = resolve_target(ctx)
    key_id = uid or name.lower()
    if not key_id:
        return "Usage: .warnings @user"
    count = get_warning(ctx.store, ctx.tid, key_id)
    return f"{name or '@user'}: {count}/{warn_limit(ctx.store, ctx.tid)} warnings."


@register("resetwarn", "Moderation", "warnings saaf karo", usage=".resetwarn @user", group_only=True, admin_only=True)
def cmd_resetwarn(ctx: Context):
    name, uid = resolve_target(ctx)
    key_id = uid or name.lower()
    if not key_id:
        return "Usage: .resetwarn @user"
    ctx.store.delete("warn", warn_key(ctx.tid, key_id))
    return f"✅ {name} ki warnings reset."


@register("setwarnlimit", "Moderation", "kitni warning pe remove", usage=".setwarnlimit 3", group_only=True, admin_only=True)
def cmd_setwarnlimit(ctx: Context):
    val = ctx.arg.strip()
    if not val.isdigit() or not (1 <= int(val) <= 10):
        return "Usage: .setwarnlimit 1-10"
    ctx.store.set_json("warn", f"{ctx.tid}:__limit__", {"limit": int(val)})
    return f"✅ Warn limit {val} set."


@register("antilink", "Moderation", "links block karo", usage=".antilink on|off", group_only=True, admin_only=True)
def cmd_antilink(ctx: Context):
    val = ctx.arg.strip().lower()
    if val not in ("on", "off"):
        s = get_settings(ctx)
        return f"Antilink: {'on' if s.get('antilink') else 'off'} (usage: .antilink on|off)"
    s = get_settings(ctx)
    s["antilink"] = val == "on"
    save_settings(ctx, s)
    return f"✅ Antilink {val}."


@register("antispam", "Moderation", "fast messages pakdo", usage=".antispam on|off", group_only=True, admin_only=True)
def cmd_antispam(ctx: Context):
    val = ctx.arg.strip().lower()
    if val not in ("on", "off"):
        s = get_settings(ctx)
        return f"Antispam: {'on' if s.get('antispam') else 'off'} (usage: .antispam on|off)"
    s = get_settings(ctx)
    s["antispam"] = val == "on"
    save_settings(ctx, s)
    return f"✅ Antispam {val}."


@register("badword", "Moderation", "bad words manage karo", usage=".badword add|del|list")
def cmd_badword(ctx: Context):
    sub = (ctx.args() or ["list"])[0].lower()
    words = [w for _, w in ctx.store.items("badword")]
    word = ctx.arg.split(None, 1)[1].strip().lower() if len(ctx.arg.split(None, 1)) > 1 else ""

    if sub == "add":
        if not word:
            return "Usage: .badword add <word>"
        if word in words:
            return "Yeh word already hai."
        ctx.store.set("badword", word, word)
        return f"✅ '{word}' add."
    if sub in ("del", "remove", "delete"):
        if not word:
            return "Usage: .badword del <word>"
        ctx.store.delete("badword", word)
        return f"✅ '{word}' hata diya."
    if sub in ("on", "off"):
        s = get_settings(ctx)
        s["badword"] = sub == "on"
        save_settings(ctx, s)
        return f"✅ Badword filter {sub}."
    return "Custom badwords: " + (", ".join(sorted(words)) if words else "none") + "\n.badword add|del <word>"
