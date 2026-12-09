"""Configuration loaded from environment variables / .env file."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:  # python-dotenv not installed -> only real env vars
    pass


def _bool(name: str, default: bool) -> bool:
    v = os.getenv(name)
    if v is None:
        return default
    return v.strip().lower() in ("1", "true", "yes", "on", "y")


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, "").strip())
    except Exception:
        return default


def _list(name: str) -> list[str]:
    raw = os.getenv(name, "") or ""
    return [x.strip().lstrip("@").lower() for x in raw.split(",") if x.strip()]


@dataclass
class Config:
    # Instagram session
    session_id: str = ""
    username: str = ""
    password: str = ""
    two_factor_secret: str = ""
    session_file: str = "session.json"
    # Optional proxy, e.g. http://user:pass@host:8080 (same-country IP = safer)
    proxy: str = ""

    # Safety
    cooldown_minutes: int = 30
    limit_dms: int = 300
    limit_downloads: int = 100
    auto_read: bool = True
    temp_dir: str = "tmp"
    tts_lang: str = "hi"

    # Polling
    poll_seconds: int = 60
    max_threads: int = 20
    max_messages_per_poll: int = 6

    # What to handle
    handle_groups: bool = True
    handle_dms: bool = True
    # DMs from these usernames are never auto-replied (comma separated)
    dm_ignore: list[str] = field(default_factory=list)
    enable_welcome: bool = True
    enable_bye: bool = True
    enable_rules: bool = True
    enable_badword: bool = True
    remove_on_badword: bool = False

    # Anti-spam / safety
    reply_cooldown_seconds: int = 45
    send_delay_min: float = 2.0
    send_delay_max: float = 5.0

    # AI (OpenAI-compatible endpoint: OpenAI, Groq, OpenRouter, local...)
    ai_base_url: str = "https://api.openai.com/v1"
    ai_api_key: str = ""
    ai_model: str = "gpt-4o-mini"
    ai_max_tokens: int = 120
    ai_temperature: float = 0.8
    ai_system_prompt: str = (
        "Tum Instagram group ke ek friendly member ho. Hinglish (Roman) me chhota, "
        "natural jawab do (max 120 characters). Gaali mat do, spam mat karo, "
        "kisi ki personal info mat maango. Sirf jawab likho, koi label nahi."
    )

    # Admin / commands
    admin_usernames: list[str] = field(default_factory=list)
    allow_remove_command: bool = True

    # Storage
    state_path: str = "state.db"


def load() -> Config:
    cfg = Config(
        session_id=os.getenv("IG_SESSION_ID", "").strip(),
        username=os.getenv("IG_USERNAME", "").strip(),
        password=os.getenv("IG_PASSWORD", "").strip(),
        two_factor_secret=os.getenv("IG_2FA_SECRET", "").strip(),
        session_file=os.getenv("SESSION_FILE", "session.json").strip() or "session.json",
        proxy=os.getenv("IG_PROXY", "").strip(),
        cooldown_minutes=_int("COOLDOWN_MINUTES", 30),
        limit_dms=_int("LIMIT_DMS", 300),
        limit_downloads=_int("LIMIT_DOWNLOADS", 100),
        auto_read=_bool("AUTO_READ", True),
        temp_dir=os.getenv("TEMP_DIR", "tmp").strip() or "tmp",
        tts_lang=os.getenv("TTS_LANG", "hi").strip() or "hi",
        poll_seconds=_int("POLL_SECONDS", 60),
        max_threads=_int("MAX_THREADS", 20),
        max_messages_per_poll=_int("MAX_MESSAGES_PER_POLL", 6),
        handle_groups=_bool("HANDLE_GROUPS", True),
        handle_dms=_bool("HANDLE_DMS", True),
        dm_ignore=_list("DM_IGNORE"),
        enable_welcome=_bool("ENABLE_WELCOME", True),
        enable_bye=_bool("ENABLE_BYE", True),
        enable_rules=_bool("ENABLE_RULES", True),
        enable_badword=_bool("ENABLE_BADWORD", True),
        remove_on_badword=_bool("REMOVE_ON_BADWORD", False),
        reply_cooldown_seconds=_int("REPLY_COOLDOWN_SECONDS", 45),
        send_delay_min=float(os.getenv("SEND_DELAY_MIN", "2")),
        send_delay_max=float(os.getenv("SEND_DELAY_MAX", "5")),
        ai_base_url=os.getenv("AI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        ai_api_key=os.getenv("AI_API_KEY", "").strip(),
        ai_model=os.getenv("AI_MODEL", "gpt-4o-mini").strip(),
        ai_max_tokens=_int("AI_MAX_TOKENS", 120),
        ai_temperature=float(os.getenv("AI_TEMPERATURE", "0.8")),
        admin_usernames=_list("ADMIN_USERNAMES"),
        allow_remove_command=_bool("ALLOW_REMOVE_COMMAND", True),
        state_path=os.getenv("STATE_PATH", "state.db"),
    )
    if os.getenv("AI_SYSTEM_PROMPT"):
        cfg.ai_system_prompt = os.getenv("AI_SYSTEM_PROMPT", cfg.ai_system_prompt)
    return cfg
