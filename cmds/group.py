"""Group management commands."""
from __future__ import annotations

from .core import Context, get_settings, register, save_settings


def _users(ctx: Context):
    thread = ctx.thread
    return list(getattr(thread, "users", None) or [])


def _username(u) -> str:
    return str(getattr(u, "username", "") or "")


@register("groupinfo", "Group", "group ki details", aliases=["ginfo", "groupdesc"], group_only=True)
def cmd_groupinfo(ctx: Context):
    users = _users(ctx)
    title = ctx.bot.thread_name(ctx.thread)
    admins = [n for n in ctx.bot.admin_usernames if n]
    return (
        f"📛 {title}\n"
        f"🆔 {ctx.tid}\n"
        f"👥 Members: {len(users)}\n"
        f"🛡 Bot admins: {', '.join('@' + a for a in admins) if admins else 'owner'}"
    )


@register("members", "Group", "member list", aliases=["memberlist"], group_only=True)
def cmd_members(ctx: Context):
    names = [n for n in (_username(u) for u in _users(ctx)) if n]
    if not names:
        return "Member list nahi mil rahi (Instagram limit)."
    page = ctx.arg.strip()
    per_page = 25
    if page.isdigit():
        p = max(1, int(page))
        chunk = names[(p - 1) * per_page: p * per_page]
        return "\n".join(f"{i + 1 + (p - 1) * per_page}. @{n}" for i, n in enumerate(chunk))
    head = names[:30]
    more = "" if len(names) <= 30 else f"\n... +{len(names) - 30} aur (.members 2)"
    return "\n".join(f"{i + 1}. @{n}" for i, n in enumerate(head)) + more


@register("admins", "Group", "bot admins list", aliases=["staff"], group_only=True)
def cmd_admins(ctx: Context):
    names = ctx.bot.admin_usernames or ["not._.ur._.rauf_"]
    return "🛡 Admins: " + ", ".join("@" + n for n in names)


@register("tagall", "Group", "sabko mention karo", usage=".tagall <message>", aliases=["everyone", "all"], group_only=True, admin_only=True)
def cmd_tagall(ctx: Context):
    names = [n for n in (_username(u) for u in _users(ctx)) if n][:25]
    if not names:
        return "Koi member nahi mila."
    body = ctx.arg.strip() or "sab log idhar aao"
    return "📢 " + body + "\n" + " ".join("@" + n for n in names)


@register("tag", "Group", "kisi ko mention karo", usage=".tag @user <message>", group_only=True)
def cmd_tag(ctx: Context):
    parts = ctx.args()
    if not parts:
        return "Usage: .tag @user <message>"
    target = parts[0].lstrip("@")
    rest = " ".join(parts[1:]).strip() or "dekho"
    return f"📣 @{target} {rest}"


@register("rules", "Group", "group rules", group_only=True)
def cmd_rules(ctx: Context):
    s = get_settings(ctx)
    custom = (s.get("rules_text") or "").strip()
    if custom:
        return "📌 GROUP RULES\n" + custom
    from messages import RULES_TEXT

    return RULES_TEXT


@register("setrules", "Group", "rules set karo", usage=".setrules <text>", group_only=True, admin_only=True)
def cmd_setrules(ctx: Context):
    text = ctx.arg.strip()
    if not text:
        return "Usage: .setrules <rules text>"
    s = get_settings(ctx)
    s["rules_text"] = text[:1500]
    s["rules"] = True
    save_settings(ctx, s)
    return "✅ Rules save ho gaye."


@register("welcome", "Group", "welcome on/off", usage=".welcome on|off", group_only=True, admin_only=True)
def cmd_welcome(ctx: Context):
    val = ctx.arg.strip().lower()
    if val not in ("on", "off"):
        return "Usage: .welcome on|off"
    s = get_settings(ctx)
    s["welcome"] = val == "on"
    save_settings(ctx, s)
    return f"✅ Welcome {val}."


@register("setwelcome", "Group", "welcome message set", usage=".setwelcome <text> ({name} use karo)", group_only=True, admin_only=True)
def cmd_setwelcome(ctx: Context):
    text = ctx.arg.strip()
    if not text:
        return "Usage: .setwelcome <text> — {name} ki jagah naam aayega."
    s = get_settings(ctx)
    s["welcome_text"] = text[:500]
    save_settings(ctx, s)
    return "✅ Welcome message set."


@register("goodbye", "Group", "goodbye on/off", usage=".goodbye on|off", group_only=True, admin_only=True)
def cmd_goodbye(ctx: Context):
    val = ctx.arg.strip().lower()
    if val not in ("on", "off"):
        return "Usage: .goodbye on|off"
    s = get_settings(ctx)
    s["goodbye"] = val == "on"
    save_settings(ctx, s)
    return f"✅ Goodbye {val}."


@register("setgoodbye", "Group", "goodbye message set", usage=".setgoodbye <text>", group_only=True, admin_only=True)
def cmd_setgoodbye(ctx: Context):
    text = ctx.arg.strip()
    if not text:
        return "Usage: .setgoodbye <text> — {name} ki jagah naam aayega."
    s = get_settings(ctx)
    s["goodbye_text"] = text[:500]
    save_settings(ctx, s)
    return "✅ Goodbye message set."


@register("enable", "Group", "command chalu karo", usage=".enable <command>", aliases=["enablecmd"], admin_only=True)
def cmd_enable(ctx: Context):
    name = ctx.arg.strip().lower().lstrip(".@")
    if not name:
        return "Usage: .enable <command>"
    s = get_settings(ctx)
    disabled = [c for c in (s.get("disabled") or []) if c != name]
    s["disabled"] = disabled
    save_settings(ctx, s)
    return f"✅ .{name} chalu."


@register("disable", "Group", "command band karo", usage=".disable <command>", aliases=["disablecmd"], admin_only=True)
def cmd_disable(ctx: Context):
    name = ctx.arg.strip().lower().lstrip(".@")
    if not name:
        return "Usage: .disable <command>"
    if name in ("help", "menu", "enable", "disable", "settings"):
        return "Is command ko band nahi kar sakte."
    s = get_settings(ctx)
    disabled = list(s.get("disabled") or [])
    if name not in disabled:
        disabled.append(name)
    s["disabled"] = disabled
    save_settings(ctx, s)
    return f"🔕 .{name} band."


@register("settings", "Group", "is chat ki settings", aliases=["groupconfig", "groupmode"])
def cmd_settings(ctx: Context):
    s = get_settings(ctx)
    lines = ["⚙️ SETTINGS", f"Chat: {ctx.tid}"]
    for key in ("welcome", "goodbye", "rules", "badword", "antilink", "antispam"):
        lines.append(f"{key}: {'on' if s.get(key) else 'off'}")
    disabled = s.get("disabled") or []
    lines.append("disabled: " + (", ".join(disabled) if disabled else "none"))
    return "\n".join(lines)


@register("groupstats", "Group", "group ke numbers", group_only=True)
def cmd_groupstats(ctx: Context):
    users = _users(ctx)
    return (
        f"📊 {ctx.bot.thread_name(ctx.thread)}\n"
        f"Members: {len(users)}\n"
        f"Tracked users: {ctx.store.count('eco')}\n"
        f"Chat id: {ctx.tid}"
    )


@register("poll", "Group", "text poll banao", usage=".poll Question | option1 | option2", group_only=True, admin_only=True)
def cmd_poll(ctx: Context):
    raw = ctx.arg.strip()
    if "|" not in raw:
        return "Usage: .poll Question | option1 | option2"
    parts = [p.strip() for p in raw.split("|") if p.strip()]
    if len(parts) < 3:
        return "Kam se kam 2 options do: .poll Question | A | B"
    q, opts = parts[0], parts[1:6]
    emojis = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣"]
    lines = [f"📊 {q}"] + [f"{emojis[i]} {o}" for i, o in enumerate(opts)]
    lines.append("Number reply karke vote karo.")
    return "\n".join(lines)
