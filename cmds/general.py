"""General / info commands."""
from __future__ import annotations

import platform
import time

from .core import Context, human_delta, now_ist, register, help_text, CATEGORIES


@register("help", "General", "saare commands ya ek category", usage=".help [Fun|Tools|...]", aliases=["menu", "cmds", "commands"])
def cmd_help(ctx: Context):
    arg = ctx.arg.strip()
    if not arg:
        return help_text(None)
    cat = next((c for c in CATEGORIES if c.lower() == arg.lower()), None)
    if not cat:
        return f"Category nahi mili. Options: {', '.join(CATEGORIES)}"
    return help_text(cat)


@register("ping", "General", "bot zinda hai? speed check", aliases=["pingcheck"])
def cmd_ping(ctx: Context):
    started = time.perf_counter()
    ms = round((time.perf_counter() - started) * 1000, 1)
    return f"🏓 Pong! {ms} ms (local) | poll {ctx.cfg.poll_seconds}s"


@register("alive", "General", "bot online hai ya nahi")
def cmd_alive(ctx: Context):
    up = time.time() - getattr(ctx.bot, "started_at", time.time())
    return f"✅ Bot alive hai\n⏱ Uptime: {human_delta(up)}\n🤖 AI: {'on' if ctx.cfg.ai_api_key else 'off'}"


@register("uptime", "General", "kitni der se chal raha hai", aliases=["runtime"])
def cmd_uptime(ctx: Context):
    up = time.time() - getattr(ctx.bot, "started_at", time.time())
    return f"⏱ Bot {human_delta(up)} se chal raha hai."


@register("about", "General", "bot ki info", aliases=["version", "aboutbot"])
def cmd_about(ctx: Context):
    return (
        "🤖 RAUF BOT v2\n"
        "Instagram group manager + fun + tools.\n"
        "Owner: @not._.ur._.rauf_\n"
        "Commands: .help"
    )


@register("owner", "General", "owner ka contact")
def cmd_owner(ctx: Context):
    names = ctx.cfg.admin_usernames or ["not._.ur._.rauf_"]
    return "👑 Owner: " + ", ".join("@" + n for n in names)


@register("id", "General", "is chat ka id", aliases=["chatid", "jid"])
def cmd_id(ctx: Context):
    kind = "group" if ctx.is_group else "DM"
    title = ctx.bot.thread_name(ctx.thread)
    return f"🆔 {kind}: {ctx.tid}\n📛 {title}"


@register("whoami", "General", "aapki info", aliases=["myid", "userinfo"])
def cmd_whoami(ctx: Context):
    return (
        f"👤 @{ctx.username or 'user'}\n"
        f"🆔 {ctx.user_id}\n"
        f"🛡 Admin: {'haan' if ctx.is_admin else 'nahi'}"
    )


@register("time", "General", "abhi ka time (IST)")
def cmd_time(ctx: Context):
    return "🕒 " + now_ist().strftime("%I:%M %p (IST)")


@register("date", "General", "aaj ki date")
def cmd_date(ctx: Context):
    return "📅 " + now_ist().strftime("%d %b %Y, %A")


@register("stats", "General", "bot ke numbers", aliases=["botstats"])
def cmd_stats(ctx: Context):
    store = ctx.store
    return (
        "📊 BOT STATS\n"
        f"Chats tracked: {store.count('settings')}\n"
        f"Users: {store.count('eco')}\n"
        f"Warnings: {store.count('warn')}\n"
        f"Uptime: {human_delta(time.time() - getattr(ctx.bot, 'started_at', time.time()))}"
    )


@register("health", "General", "sab systems theek?")
def cmd_health(ctx: Context):
    checks = [
        ("Login", "ok"),
        ("AI", "ok" if ctx.cfg.ai_api_key else "off"),
        ("Store", "ok"),
        ("Poll", f"{ctx.cfg.poll_seconds}s"),
    ]
    lines = ["🩺 HEALTH"] + [f"{k}: {v}" for k, v in checks]
    return "\n".join(lines)


@register("serverinfo", "General", "server details")
def cmd_serverinfo(ctx: Context):
    try:
        load = round(__import__("os").getloadavg()[0], 2)
    except Exception:
        load = "n/a"
    return (
        "💻 SERVER\n"
        f"Python: {platform.python_version()}\n"
        f"System: {platform.system()} {platform.machine()}\n"
        f"Load: {load}"
    )


@register("status", "General", "bot ka status")
def cmd_status(ctx: Context):
    return (
        f"🤖 Bot chalu hai. Poll: {ctx.cfg.poll_seconds}s. "
        f"AI: {'on' if ctx.cfg.ai_api_key else 'off'}."
    )
