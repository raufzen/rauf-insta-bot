"""Owner / admin controls."""
from __future__ import annotations

from .core import Context, register


@register("off", "Owner", "is chat me bot band", aliases=["band", "pause", "stop"], admin_only=True)
def cmd_off(ctx: Context):
    ctx.store.set_paused(ctx.tid, True)
    return "🔕 Is chat me bot band. Chalu karne ke liye: .on"


@register("on", "Owner", "is chat me bot chalu", aliases=["chalu", "resume", "start"], admin_only=True)
def cmd_on(ctx: Context):
    ctx.store.set_paused(ctx.tid, False)
    return "🔔 Bot chalu hai."


@register("remove", "Owner", "member remove karo", usage=".remove @user", group_only=True, admin_only=True)
def cmd_remove(ctx: Context):
    target = (ctx.args() or [""])[0].lstrip("@")
    if not target:
        return "Usage: .remove @user"
    if not ctx.cfg.allow_remove_command:
        return "Remove command config me band hai."
    try:
        uid = str(ctx.cl.user_id_from_username(target))
        ctx.bot._remove_user(ctx.tid, uid)
        return f"🚫 @{target} ko remove kar diya."
    except Exception:
        return f"❌ @{target} ko remove nahi kar paya (admin rights check karo)."


@register("broadcast", "Owner", "sab groups me message bhejo", usage=".broadcast <text>", owner_only=True)
def cmd_broadcast(ctx: Context):
    text = ctx.arg.strip()
    if not text:
        return "Usage: .broadcast <text>"
    sent = 0
    failed = 0
    try:
        threads = ctx.cl.direct_threads(amount=ctx.cfg.max_threads)
    except Exception:
        return "❌ Threads list nahi mili."
    for th in threads:
        if not getattr(th, "is_group", False):
            continue
        try:
            ctx.bot.send(str(th.id), "📢 " + text[:500], force=True)
            sent += 1
        except Exception:
            failed += 1
    return f"📢 Broadcast: {sent} groups me bheja, {failed} fail."


@register("dm", "Owner", "DM auto-reply on/off + ignore list", usage=".dm on|off|status | .dm ignore @user | .dm unignore @user | .dm ignored", admin_only=True)
def cmd_dm(ctx: Context):
    parts = (ctx.arg or "").split()
    if not parts:
        state = "on" if ctx.bot.dm_enabled() else "off"
        return (
            f"📩 DM auto-reply: {state}\n"
            ".dm off — sab DM replies band\n"
            ".dm ignore @user — ek user ko chhodo\n"
            ".dm ignored — ignore list"
        )
    sub = parts[0].lower()
    if sub in ("on", "off"):
        ctx.store.set("settings", "dm_enabled", sub)
        if sub == "off":
            return "🔕 DM auto-reply off. Ab kisi ko DM reply nahi jayega (owner ke commands chalenge)."
        return "🔔 DM auto-reply on."
    if sub == "status":
        ign = sorted(k for k, _v in ctx.store.items("dmignore"))
        state = "on" if ctx.bot.dm_enabled() else "off"
        return f"📩 DM auto-reply: {state}\n🙈 Ignored: {', '.join('@' + x for x in ign) or 'koi nahi'}"
    if sub in ("ignore", "unignore"):
        if len(parts) < 2:
            return f"Usage: .dm {sub} @user"
        user = parts[1].lstrip("@").lower()
        if sub == "ignore":
            ctx.store.set("dmignore", user, "1")
            return f"🙈 @{user} ignore list me. Inhe DM reply nahi jayega."
        ctx.store.delete("dmignore", user)
        return f"👀 @{user} ignore list se nikal diya."
    if sub == "ignored":
        ign = sorted(k for k, _v in ctx.store.items("dmignore"))
        return "🙈 Ignored: " + (", ".join("@" + x for x in ign) if ign else "koi nahi")
    return "Usage: .dm on|off|status | .dm ignore @user | .dm unignore @user | .dm ignored"


@register("limits", "Owner", "aaj ki limits dekho", aliases=["limit"])
def cmd_limits(ctx: Context):
    snap = ctx.bot.limits.snapshot()
    lines = ["📊 AAJ KI LIMITS"]
    for action, data in snap.items():
        lines.append(f"{action}: {data['used']}/{data['cap']} (baaki {data['left']})")
    left = ctx.bot.limits.cooldown_left()
    if left:
        lines.append(f"⏳ Cooldown: {left // 60}m {left % 60}s")
    return "\n".join(lines)


@register("autoread", "Owner", "seen receipts on/off", usage=".autoread on|off", admin_only=True)
def cmd_autoread(ctx: Context):
    val = ctx.arg.strip().lower()
    if val not in ("on", "off"):
        return f"Autoread: {'on' if ctx.cfg.auto_read else 'off'}"
    ctx.cfg.auto_read = val == "on"
    return f"✅ Autoread {val} (restart ke baad .env se aayega)"


@register("clearsession", "Owner", "session file hatao (panel restart ke baad)", owner_only=True, hidden=True)
def cmd_clearsession(ctx: Context):
    return "Session file manually delete karo: session.json (ya .env me naya IG_SESSION_ID daalo)."
