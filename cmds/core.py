"""Command framework: context, registry, permissions, help text."""
from __future__ import annotations

import ast
import math
import random
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

IST = timezone(timedelta(hours=5, minutes=30), "IST")
PREFIXES = (".", "@rauf", "@raufbot")

MAX_TEXT = 900  # Instagram DM safe chunk size


@dataclass
class Context:
    bot: Any
    thread: Any
    tid: str
    is_group: bool
    msg: Any
    text: str
    cmd: str
    arg: str
    user_id: str
    username: str
    name: str
    is_admin: bool
    is_owner: bool
    reply_to_bot: bool = False
    extra: dict = field(default_factory=dict)

    @property
    def cfg(self):
        return self.bot.cfg

    @property
    def store(self):
        return self.bot.store

    @property
    def cl(self):
        return self.bot.cl

    def send(self, text: str) -> bool:
        return self.bot.send(self.tid, text, force=True)

    def args(self) -> list[str]:
        return self.arg.split()


@dataclass
class Command:
    name: str
    func: Callable[[Context], Any]
    category: str
    desc: str
    usage: str = ""
    aliases: tuple[str, ...] = ()
    group_only: bool = False
    dm_only: bool = False
    admin_only: bool = False
    owner_only: bool = False
    hidden: bool = False


REGISTRY: dict[str, Command] = {}
ALIASES: dict[str, str] = {}
CATEGORIES = ["General", "Group", "Moderation", "Fun", "Economy", "Tools", "Media", "AI", "Owner"]


def register(
    name: str,
    category: str,
    desc: str,
    usage: str = "",
    aliases: tuple[str, ...] | list[str] = (),
    group_only: bool = False,
    dm_only: bool = False,
    admin_only: bool = False,
    owner_only: bool = False,
    hidden: bool = False,
):
    def deco(func: Callable[[Context], Any]):
        cmd = Command(
            name=name,
            func=func,
            category=category,
            desc=desc,
            usage=usage,
            aliases=tuple(aliases),
            group_only=group_only,
            dm_only=dm_only,
            admin_only=admin_only,
            owner_only=owner_only,
            hidden=hidden,
        )
        REGISTRY[name] = cmd
        for a in cmd.aliases:
            ALIASES[a] = name
        return func

    return deco


def resolve(token: str) -> Command | None:
    t = token.lower().lstrip(".@")
    if t in REGISTRY:
        return REGISTRY[t]
    if t in ALIASES:
        return REGISTRY[ALIASES[t]]
    return None


# ---------------------------------------------------------------------------
# settings per thread
# ---------------------------------------------------------------------------
def default_settings(ctx: Context) -> dict:
    return {
        "welcome": ctx.cfg.enable_welcome,
        "goodbye": ctx.cfg.enable_bye,
        "rules": ctx.cfg.enable_rules,
        "badword": ctx.cfg.enable_badword,
        "antilink": False,
        "antispam": True,
        "disabled": [],
        "rules_text": "",
        "welcome_text": "",
        "goodbye_text": "",
    }


def get_settings(ctx: Context) -> dict:
    s = default_settings(ctx)
    stored = ctx.store.get_json("settings", ctx.tid, {}) or {}
    if isinstance(stored, dict):
        s.update(stored)
    return s


def save_settings(ctx: Context, s: dict) -> None:
    ctx.store.set_json("settings", ctx.tid, s)


def thread_disabled(ctx: Context, cmd: str) -> bool:
    s = get_settings(ctx)
    return cmd in (s.get("disabled") or [])


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def now_ist() -> datetime:
    return datetime.now(IST)


def human_delta(seconds: float) -> str:
    seconds = int(max(0, seconds))
    d, rem = divmod(seconds, 86400)
    h, rem = divmod(rem, 3600)
    m, s = divmod(rem, 60)
    parts = []
    if d:
        parts.append(f"{d}d")
    if h:
        parts.append(f"{h}h")
    if m:
        parts.append(f"{m}m")
    if s and not parts:
        parts.append(f"{s}s")
    return " ".join(parts) or "0s"


def parse_duration(text: str) -> int | None:
    """'10m', '2h', '1d', '90s' -> seconds."""
    m = re.fullmatch(r"\s*(\d+)\s*(s|sec|m|min|h|hr|d|day)?\s*", text or "", re.I)
    if not m:
        return None
    n = int(m.group(1))
    unit = (m.group(2) or "m").lower()
    mult = {"s": 1, "sec": 1, "m": 60, "min": 60, "h": 3600, "hr": 3600, "d": 86400, "day": 86400}[unit]
    return n * mult


def clamp_text(text: str) -> list[str]:
    text = (text or "").strip()
    if len(text) <= MAX_TEXT:
        return [text] if text else []
    out = []
    while text:
        cut = text.rfind("\n", 0, MAX_TEXT)
        if cut < MAX_TEXT // 2:
            cut = text.rfind(" ", 0, MAX_TEXT)
        if cut < MAX_TEXT // 2:
            cut = MAX_TEXT
        out.append(text[:cut].strip())
        text = text[cut:].strip()
    return out


_SAFE_AST = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Add, ast.Sub,
             ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow, ast.USub, ast.UAdd,
             ast.Load, ast.Call, ast.Name, ast.Tuple)


def safe_calc(expr: str) -> str:
    expr = (expr or "").strip().replace("^", "**").replace("x", "*")
    if not expr or len(expr) > 120:
        return "❌ Expression chhota likho."
    try:
        tree = ast.parse(expr, mode="eval")
        for node in ast.walk(tree):
            if not isinstance(node, _SAFE_AST):
                return "❌ Sirf + - * / % ** aur () allowed hai."
            if isinstance(node, ast.Call) and not (isinstance(node.func, ast.Name) and node.func.id in ("round", "abs")):
                return "❌ Function allowed nahi."
            if isinstance(node, ast.Name) and node.id not in ("round", "abs"):
                return "❌ Naam allowed nahi."
        val = eval(compile(tree, "<calc>", "eval"), {"__builtins__": {}, "round": round, "abs": abs}, {})
        if isinstance(val, float) and val.is_integer():
            val = int(val)
        return f"🧮 {expr} = {val}"
    except ZeroDivisionError:
        return "❌ Zero se divide nahi hota."
    except Exception:
        return "❌ Expression galat hai."


def mention(username: str) -> str:
    return "@" + username.lstrip("@") if username else "bhai"


def pick(seq):
    return random.choice(seq)


def level_for(xp: int) -> int:
    return max(1, int(math.sqrt(max(0, xp) / 50)) + 1)


def xp_for_level(level: int) -> int:
    return max(0, (level - 1) ** 2 * 50)


# ---------------------------------------------------------------------------
# dispatch
# ---------------------------------------------------------------------------
def parse(text: str) -> tuple[str, str] | None:
    raw = (text or "").strip()
    low = raw.lower()
    body = None
    for p in PREFIXES:
        if low == p or low.startswith(p + " ") or (p == "." and raw.startswith(".")):
            body = raw[len(p):].strip()
            break
    if body is None:
        return None
    if not body:
        return "", ""
    parts = body.split(None, 1)
    cmd = parts[0].lower().strip("!,")
    arg = parts[1].strip() if len(parts) > 1 else ""
    return cmd, arg


def dispatch(ctx: Context) -> str:
    """Run a command if ctx.cmd is known. Returns a status string."""
    if not ctx.cmd:
        return "empty"
    c = resolve(ctx.cmd)
    if c is None:
        return "unknown"
    if c.group_only and not ctx.is_group:
        ctx.send("Yeh command group me chalti hai.")
        return "denied"
    if c.dm_only and ctx.is_group:
        ctx.send("Yeh command sirf DM me chalti hai.")
        return "denied"
    if c.admin_only and not (ctx.is_admin or ctx.is_owner):
        ctx.send("Sirf admin yeh command chala sakta hai.")
        return "denied"
    if c.owner_only and not ctx.is_owner:
        ctx.send("Sirf owner yeh command chala sakta hai.")
        return "denied"
    if thread_disabled(ctx, c.name) and not ctx.is_owner:
        ctx.send(f".{c.name} is chat me band hai.")
        return "disabled"
    try:
        result = c.func(ctx)
    except Exception as e:  # handler bug -> user ko clean reply
        ctx.bot.log.exception("command .%s failed", c.name)
        ctx.send("⚠️ Command me error aa gaya, dobara try karo.")
        return f"error:{e}"
    if result is None:
        return "ok"
    if isinstance(result, (list, tuple)):
        for part in result:
            for chunk in clamp_text(str(part)):
                ctx.send(chunk)
    else:
        for chunk in clamp_text(str(result)):
            ctx.send(chunk)
    return "ok"


def help_text(category: str | None = None) -> str:
    lines = ["🤖 RAUF BOT — COMMANDS", ""]
    if category:
        items = [c for c in REGISTRY.values() if c.category == category and not c.hidden]
        if not items:
            return f"Category '{category}' khali hai."
        lines.append(f"— {category} —")
        for c in sorted(items, key=lambda x: x.name):
            lines.append(f".{c.name} — {c.desc}")
        lines.append("")
        lines.append("Detail: .help <category> | .helpsearch <word>")
        return "\n".join(lines).strip()

    for cat in CATEGORIES:
        items = [c for c in REGISTRY.values() if c.category == cat and not c.hidden]
        if not items:
            continue
        lines.append(f"• {cat} ({len(items)}) — .help {cat}")
    lines.append("")
    lines.append("Prefix: . ya @rauf")
    lines.append("Search: .helpsearch <word>")
    return "\n".join(lines).strip()


def load_all() -> None:
    """Import command modules so they register themselves."""
    from . import ai_cmds, economy, fun, games, general, group, media, moderation, owner, tools  # noqa: F401
