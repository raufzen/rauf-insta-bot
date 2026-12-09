"""AI reply via any OpenAI-compatible endpoint (OpenAI, Groq, OpenRouter, local LLM)."""
from __future__ import annotations

import logging

import requests

log = logging.getLogger("instabot.ai")


def ask(cfg, prompt: str, system: str | None = None, max_tokens: int = 400) -> str | None:
    """One-shot question to the configured AI (no chat history)."""
    if not cfg.ai_api_key:
        return None
    messages = [
        {"role": "system", "content": system or "Tum ek helpful Hinglish assistant ho. Chhota aur clear jawab do."},
        {"role": "user", "content": prompt},
    ]
    try:
        r = requests.post(
            cfg.ai_base_url + "/chat/completions",
            headers={
                "Authorization": "Bearer " + cfg.ai_api_key,
                "Content-Type": "application/json",
            },
            json={
                "model": cfg.ai_model,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": 0.7,
            },
            timeout=40,
        )
        if r.status_code >= 400:
            log.warning("AI HTTP %s: %s", r.status_code, r.text[:200])
            return None
        data = r.json()
        text = (data.get("choices") or [{}])[0].get("message", {}).get("content", "")
        text = (text or "").strip().replace("**", "").replace("`", "")
        return text[:1500] or None
    except Exception as e:
        log.warning("AI ask failed: %s", e)
        return None


def reply(cfg, history: list[dict], user_msg: str) -> str | None:
    """Return a short Hinglish reply, or None if AI is not configured / failed."""
    if not cfg.ai_api_key:
        return None
    messages = [{"role": "system", "content": cfg.ai_system_prompt}]
    for h in history[-6:]:
        role = "assistant" if h.get("me") else "user"
        content = (h.get("name", "") + ": " + h.get("text", "")).strip(": ")
        if content:
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": user_msg})

    try:
        r = requests.post(
            cfg.ai_base_url + "/chat/completions",
            headers={
                "Authorization": "Bearer " + cfg.ai_api_key,
                "Content-Type": "application/json",
            },
            json={
                "model": cfg.ai_model,
                "messages": messages,
                "max_tokens": cfg.ai_max_tokens,
                "temperature": cfg.ai_temperature,
            },
            timeout=25,
        )
        if r.status_code >= 400:
            log.warning("AI HTTP %s: %s", r.status_code, r.text[:200])
            return None
        data = r.json()
        text = (data.get("choices") or [{}])[0].get("message", {}).get("content", "")
        text = (text or "").strip().strip('"').replace("\n", " ").replace("**", "").replace("`", "")
        return text[:300] or None
    except Exception as e:  # network, JSON, ...
        log.warning("AI failed: %s", e)
        return None
