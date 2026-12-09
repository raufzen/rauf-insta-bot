"""Fixed Hinglish texts + small helpers (bad words, canned replies)."""
from __future__ import annotations

import re

RULES_TEXT = (
    "📌 GROUP RULES 📌\n"
    "1) Sabki respect karo\n"
    "2) Gaali/spam mat karo\n"
    "3) Links/promo mat bhejo\n"
    "4) Personal info share mat karo\n"
    "5) Drama se door raho\n"
    "6) Admin ki baat maano\n"
    "7) Masti full 😎"
)

WELCOME_TEXT = "🎉 Welcome {name}! Group me aapka swagat hai — rules follow karke masti karo 😎"
BYE_TEXT = "👋 Bye {name}! Take care, phir milenge ✨"
WARN_TEXT = "⚠️ {name}, gaali mat do bhai. Warning de raha hoon — warna group se remove kar diya jayega."
REMOVED_TEXT = "🚫 {name} ko group se remove kar diya gaya (rules violation)."

BAD_WORDS = [
    "bc", "mc", "bkl", "bsdk", "madarchod", "behenchod", "bhosdi", "bhosdike",
    "chutiya", "chutiye", "gandu", "harami", "kutta", "kamina", "kamine",
    "randi", "laude", "loda", "jhatu", "suar", "fuck", "fucking", "bitch",
    "asshole", "bastard", "motherfucker",
]

_BAD_RE = re.compile(
    r"(?<![a-z0-9])(" + "|".join(re.escape(w) for w in BAD_WORDS) + r")(?![a-z0-9])",
    re.I,
)

# Order matters: check longer/more specific answers first.
_CANNED = [
    (r"\b(gm|good\s*morning)\b", "Good morning! ☀️"),
    (r"\b(gn|good\s*night)\b", "Good night! 🌙"),
    (r"\b(hi+|hello+|hey+|hlo|namaste|salam)\b", "Hello! Kya haal hai? 😄"),
    (r"\b(kaise\s*ho|kaisi\s*ho|kya\s*haal|how\s*are\s*you)\b", "Main mast! Tum batao 😄"),
    (r"\b(thank|thanks|thx|shukriya)\b", "Anytime! 🙌"),
    (r"\b(bye|tata|goodbye|alvida)\b", "Bye! Take care ✨"),
    (r"\b(name|naam)\b", "Main Rauf ka bot hoon 🤖"),
    (r"\b(love|pyar|pyarr|i\s*love\s*you)\b", "Aww 🥰"),
    (r"(😂|🤣|\blol\b|\bhaha\b|\bhehe\b)", "😂😂"),
]


def has_bad_word(text: str) -> bool:
    return bool(_BAD_RE.search(text or ""))


def canned_reply(text: str) -> str:
    low = " " + (text or "").lower() + " "
    for pattern, answer in _CANNED:
        if re.search(pattern, low):
            return answer
    if "?" in (text or ""):
        return "Hmm, thoda aur batao? 🤔"
    return "Haan bolo 😄"


def action_text(msg) -> str:
    """Best-effort text of an Instagram action_log message."""
    parts = [(getattr(msg, "text", "") or "")]
    al = getattr(msg, "action_log", None)
    if al is not None:
        for attr in ("description", "text", "bold_text"):
            v = getattr(al, attr, None)
            if isinstance(v, str) and v:
                parts.append(v)
        if not any(isinstance(getattr(al, a, None), str) for a in ("description", "text")):
            try:
                parts.append(str(al))
            except Exception:
                pass
    return " ".join(p for p in parts if p).strip()


_ADD = re.compile(r"^(.+?)\s+added\s+(.+?)\s+to\s+the\s+group", re.I)
_JOIN = re.compile(r"^(.+?)\s+joined\s+(?:the\s+)?group", re.I)
_REMOVE = re.compile(r"^(.+?)\s+removed\s+(.+?)\s+from\s+the\s+group", re.I)
_LEAVE = re.compile(r"^(.+?)\s+left\s+(?:the\s+)?group", re.I)


def parse_membership(raw: str):
    """Return ('welcome'|'bye', name) from an action_log text, else None."""
    raw = (raw or "").strip().rstrip(".")
    if not raw:
        return None
    m = _ADD.match(raw)
    if m:
        return "welcome", m.group(2).strip().lstrip("@")
    m = _JOIN.match(raw)
    if m:
        return "welcome", m.group(1).strip().lstrip("@")
    m = _REMOVE.match(raw)
    if m:
        return "bye", m.group(2).strip().lstrip("@")
    m = _LEAVE.match(raw)
    if m:
        return "bye", m.group(1).strip().lstrip("@")
    return None
