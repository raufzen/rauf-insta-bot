"""Utility tools: text, math, network lookups, notes, reminders, todo, afk."""
from __future__ import annotations

import base64
import hashlib
import json
import random as _random
import re
import secrets
import time
import uuid as _uuid

import requests

from .core import Context, REGISTRY, human_delta, parse_duration, register, safe_calc

HTTP_TIMEOUT = 12


@register("calc", "Tools", "calculator", usage=".calc 2+2*5", aliases=["math", "calculate"])
def cmd_calc(ctx: Context):
    return safe_calc(ctx.arg)


@register("calcpercent", "Tools", "percentage nikaalo", usage=".calcpercent 20 of 500")
def cmd_calcpercent(ctx: Context):
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(?:%|percent)?\s*(?:of|ka)\s*(\d+(?:\.\d+)?)\s*", ctx.arg, re.I)
    if not m:
        return "Usage: .calcpercent 20 of 500"
    pct, total = float(m.group(1)), float(m.group(2))
    return f"🧮 {pct:g}% of {total:g} = {pct * total / 100:g}"


@register("translate", "Tools", "translate karo", usage=".translate hi <text>", aliases=["trt"])
def cmd_translate(ctx: Context):
    parts = ctx.arg.split(None, 1)
    if len(parts) < 2:
        return "Usage: .translate <lang> <text> (e.g. .translate en kaise ho)"
    lang, text = parts[0], parts[1]
    try:
        r = requests.get(
            "https://translate.googleapis.com/translate_a/single",
            params={"client": "gtx", "sl": "auto", "tl": lang, "dt": "t", "q": text},
            timeout=HTTP_TIMEOUT,
        )
        data = r.json()
        out = "".join(seg[0] for seg in data[0] if seg and seg[0])
        return f"🌐 {out}"
    except Exception:
        return "❌ Translate abhi kaam nahi kar raha."


@register("weather", "Tools", "mausam dekho", usage=".weather Delhi", aliases=["mausam"])
def cmd_weather(ctx: Context):
    city = ctx.arg.strip() or "Delhi"
    try:
        r = requests.get(
            f"https://wttr.in/{requests.utils.quote(city)}",
            params={"format": "%l: %c %t (feels %f), %w, humidity %h"},
            timeout=HTTP_TIMEOUT,
            headers={"User-Agent": "curl"},
        )
        txt = (r.text or "").strip()
        return "🌦 " + txt if txt else "❌ Weather nahi mila."
    except Exception:
        return "❌ Weather service down hai."


@register("news", "Tools", "latest news", usage=".news [topic]")
def cmd_news(ctx: Context):
    import xml.etree.ElementTree as ET

    topic = ctx.arg.strip()
    url = (
        "https://news.google.com/rss/search?q=" + requests.utils.quote(topic or "India")
        if topic
        else "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"
    )
    try:
        r = requests.get(url, timeout=HTTP_TIMEOUT, headers={"User-Agent": "Mozilla/5.0"})
        root = ET.fromstring(r.content)
        items = root.findall(".//item")[:6]
        if not items:
            return "❌ Koi news nahi mili."
        lines = [f"📰 News{' — ' + topic if topic else ''}"]
        for it in items:
            title = (it.findtext("title") or "").strip()
            lines.append("• " + title[:120])
        return "\n".join(lines)
    except Exception:
        return "❌ News service down hai."


@register("define", "Tools", "word ka meaning", usage=".define hello", aliases=["meaning"])
def cmd_define(ctx: Context):
    word = ctx.arg.strip()
    if not word:
        return "Usage: .define <word>"
    try:
        r = requests.get(
            "https://api.dictionaryapi.dev/api/v2/entries/en/" + requests.utils.quote(word),
            timeout=HTTP_TIMEOUT,
        )
        data = r.json()
        if not isinstance(data, list) or not data:
            return f"❌ '{word}' ka meaning nahi mila."
        meanings = data[0].get("meanings") or []
        defs = []
        for m in meanings[:2]:
            for d in (m.get("definitions") or [])[:2]:
                defs.append(f"• ({m.get('partOfSpeech')}) {d.get('definition', '')[:150]}")
        return f"📖 {word}\n" + "\n".join(defs[:3])
    except Exception:
        return "❌ Dictionary service down hai."


@register("shorturl", "Tools", "link chhota karo", usage=".shorturl https://...")
def cmd_shorturl(ctx: Context):
    url = ctx.arg.strip()
    if not url.startswith("http"):
        return "Usage: .shorturl https://example.com"
    try:
        r = requests.get(
            "https://is.gd/create.php",
            params={"format": "simple", "url": url},
            timeout=HTTP_TIMEOUT,
        )
        if r.status_code == 200 and r.text.startswith("http"):
            return "🔗 " + r.text.strip()
        return "❌ Short link nahi bana."
    except Exception:
        return "❌ Shorturl service down hai."


@register("qr", "Tools", "QR code link banao", usage=".qr <text>")
def cmd_qr(ctx: Context):
    text = ctx.arg.strip()
    if not text:
        return "Usage: .qr <text or link>"
    return "🔳 QR: https://api.qrserver.com/v1/create-qr-code/?size=400x400&data=" + requests.utils.quote(text)


@register("password", "Tools", "strong password banao", usage=".password [length]", dm_only=True)
def cmd_password(ctx: Context):
    n = int(ctx.arg) if ctx.arg.strip().isdigit() else 16
    n = max(8, min(64, n))
    alphabet = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@#$%&*"
    pwd = "".join(secrets.choice(alphabet) for _ in range(n))
    return f"🔐 {pwd}\n(Isko safe jagah save karo.)"


@register("uuid", "Tools", "UUID banao")
def cmd_uuid(ctx: Context):
    return "🆔 " + str(_uuid.uuid4())


@register("base64", "Tools", "base64 encode/decode", usage=".base64 enc|dec <text>")
def cmd_base64(ctx: Context):
    parts = ctx.arg.split(None, 1)
    if len(parts) < 2 or parts[0] not in ("enc", "dec"):
        return "Usage: .base64 enc|dec <text>"
    try:
        if parts[0] == "enc":
            return base64.b64encode(parts[1].encode()).decode()
        return base64.b64decode(parts[1]).decode(errors="replace")
    except Exception:
        return "❌ Invalid base64."


@register("hash", "Tools", "text ka hash", usage=".hash md5|sha1|sha256 <text>", aliases=["md5"])
def cmd_hash(ctx: Context):
    parts = ctx.arg.split(None, 1)
    if len(parts) < 2:
        return "Usage: .hash md5|sha1|sha256 <text>"
    algo = parts[0].lower()
    if algo not in ("md5", "sha1", "sha256"):
        return "Algo: md5, sha1, sha256"
    h = hashlib.new(algo, parts[1].encode()).hexdigest()
    return f"#{algo}: {h}"


@register("jsonformat", "Tools", "JSON sundar karo", usage=".jsonformat {json}")
def cmd_jsonformat(ctx: Context):
    try:
        return "```\n" + json.dumps(json.loads(ctx.arg), indent=2, ensure_ascii=False)[:800] + "\n```"
    except Exception:
        return "❌ Invalid JSON."


@register("random", "Tools", "random number", usage=".random 1 100")
def cmd_random(ctx: Context):
    nums = re.findall(r"-?\d+", ctx.arg)
    if len(nums) >= 2:
        a, b = int(nums[0]), int(nums[1])
        if a > b:
            a, b = b, a
        return f"🎲 {_random.randint(a, b)}"
    return f"🎲 {_random.randint(1, 100)}"


@register("helpsearch", "Tools", "command dhundo", usage=".helpsearch <word>")
def cmd_helpsearch(ctx: Context):
    q = ctx.arg.strip().lower()
    if not q:
        return "Usage: .helpsearch <word>"
    hits = [c for c in REGISTRY.values() if q in c.name or q in c.desc.lower()]
    if not hits:
        return "Kuch nahi mila."
    return "\n".join(f".{c.name} — {c.desc}" for c in hits[:15])


@register("spellcheck", "Tools", "spelling theek karo", usage=".spellcheck <text>")
def cmd_spellcheck(ctx: Context):
    text = ctx.arg.strip()
    if not text:
        return "Usage: .spellcheck <text>"
    try:
        r = requests.post(
            "https://api.languagetool.org/v2/check",
            data={"text": text, "language": "en-US"},
            timeout=HTTP_TIMEOUT,
        )
        data = r.json()
        matches = data.get("matches") or []
        if not matches:
            return "✅ Spelling sahi hai."
        fixed = text
        for m in reversed(matches[:5]):
            if m.get("replacements"):
                off, ln = m["offset"], m["length"]
                fixed = fixed[:off] + m["replacements"][0]["value"] + fixed[off + ln:]
        return f"✍️ {fixed}"
    except Exception:
        return "❌ Spellcheck service down hai."


# ---------------------------------------------------------------------------
# reminders
# ---------------------------------------------------------------------------
@register("remind", "Tools", "reminder set karo", usage=".remind 10m <text>", aliases=["reminder"])
def cmd_remind(ctx: Context):
    parts = ctx.arg.split(None, 1)
    seconds = parse_duration(parts[0]) if parts else None
    if not seconds or len(parts) < 2:
        return "Usage: .remind 10m chai peena"
    data = ctx.store.get_json("reminders", ctx.user_id, []) or []
    rid = str(int(time.time()))[-6:] + str(len(data) + 1)
    data.append({"id": rid, "at": time.time() + seconds, "text": parts[1][:300], "tid": ctx.tid})
    ctx.store.set_json("reminders", ctx.user_id, data)
    return f"⏰ Reminder set: {human_delta(seconds)} baad — {parts[1][:80]} (id {rid})"


@register("reminderlist", "Tools", "reminders dekho", aliases=["reminders"])
def cmd_reminderlist(ctx: Context):
    data = ctx.store.get_json("reminders", ctx.user_id, []) or []
    if not data:
        return "Koi reminder nahi."
    lines = ["⏰ REMINDERS"]
    for r in data:
        left = r["at"] - time.time()
        lines.append(f"{r['id']} — {human_delta(max(0, left))} baad: {r['text'][:60]}")
    return "\n".join(lines)


@register("cancelreminder", "Tools", "reminder hatao", usage=".cancelreminder <id>")
def cmd_cancelreminder(ctx: Context):
    rid = ctx.arg.strip()
    data = ctx.store.get_json("reminders", ctx.user_id, []) or []
    left = [r for r in data if r["id"] != rid]
    if len(left) == len(data):
        return "Yeh id nahi mili."
    ctx.store.set_json("reminders", ctx.user_id, left)
    return "✅ Reminder cancel."


# ---------------------------------------------------------------------------
# notes
# ---------------------------------------------------------------------------
@register("note", "Tools", "personal notes", usage=".note add <name> <text> | .note list | .note <name>", dm_only=True)
def cmd_note(ctx: Context):
    parts = ctx.args()
    if not parts:
        return "Usage: .note add <name> <text> | .note list | .note del <name>"
    sub = parts[0].lower()
    if sub == "list":
        rows = [(k.split(":", 1)[1], v) for k, v in ctx.store.items("note") if k.startswith(ctx.user_id + ":")]
        return "\n".join(f"• {n} — {t[:50]}" for n, t in rows) or "Koi note nahi."
    if sub == "del" and len(parts) > 1:
        ctx.store.delete("note", f"{ctx.user_id}:{parts[1]}")
        return "✅ Note delete."
    if sub == "add" and len(parts) > 2:
        name = parts[1]
        text = " ".join(parts[2:])
        ctx.store.set("note", f"{ctx.user_id}:{name}", text[:1000])
        return f"✅ Note '{name}' save."
    name = parts[0]
    text = ctx.store.get("note", f"{ctx.user_id}:{name}")
    return text or f"Note '{name}' nahi mila."


# ---------------------------------------------------------------------------
# todo
# ---------------------------------------------------------------------------
@register("todo", "Tools", "to-do list", usage=".todo add <task> | list | done <n> | del <n> | clear", dm_only=True, aliases=["tasks"])
def cmd_todo(ctx: Context):
    parts = ctx.args()
    data = ctx.store.get_json("todo", ctx.user_id, []) or []
    if not parts:
        return "Usage: .todo add <task> | list | done <n> | del <n> | clear"
    sub = parts[0].lower()
    if sub == "add" and len(parts) > 1:
        data.append({"t": " ".join(parts[1:])[:200], "d": False})
        ctx.store.set_json("todo", ctx.user_id, data)
        return f"✅ Add: {' '.join(parts[1:])[:80]}"
    if sub == "list" or sub == "ls":
        if not data:
            return "List khali hai."
        return "\n".join(f"{i}. {'✅' if t['d'] else '⬜'} {t['t']}" for i, t in enumerate(data, 1))
    if sub in ("done", "del") and len(parts) > 1 and parts[1].isdigit():
        i = int(parts[1]) - 1
        if not (0 <= i < len(data)):
            return "Yeh number nahi hai."
        if sub == "done":
            data[i]["d"] = True
            ctx.store.set_json("todo", ctx.user_id, data)
            return "✅ Done."
        data.pop(i)
        ctx.store.set_json("todo", ctx.user_id, data)
        return "🗑 Delete."
    if sub == "clear":
        ctx.store.set_json("todo", ctx.user_id, [])
        return "🧹 Todo clear."
    return "Subcommands: add, list, done <n>, del <n>, clear"


# ---------------------------------------------------------------------------
# afk
# ---------------------------------------------------------------------------
@register("afk", "Tools", "AFK mode", usage=".afk <reason>")
def cmd_afk(ctx: Context):
    reason = ctx.arg.strip() or "busy hoon"
    ctx.store.set_json("afk", ctx.user_id, {"reason": reason[:150], "at": time.time(), "name": ctx.username})
    return f"😴 AFK: {reason[:80]}"


@register("back", "Tools", "AFK se wapas", aliases=["iam back"])
def cmd_back(ctx: Context):
    ctx.store.delete("afk", ctx.user_id)
    return "👋 Wapas aa gaya!"
