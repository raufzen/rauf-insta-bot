"""AI backed commands."""
from __future__ import annotations

import ai

from .core import Context, register


def _need_key(ctx: Context) -> str | None:
    if not ctx.cfg.ai_api_key:
        return "AI key set nahi hai (.env me AI_API_KEY daalo)."
    return None


@register("ai", "AI", "AI se kuch bhi poocho", usage=".ai <sawal>", aliases=["gpt", "gemini", "ask", "chat"])
def cmd_ai(ctx: Context):
    prompt = ctx.arg.strip()
    if not prompt:
        return "Usage: .ai <sawal>"
    if (err := _need_key(ctx)):
        return err
    answer = ai.ask(ctx.cfg, prompt)
    return answer or "❌ AI se jawab nahi aaya, thodi der baad try karo."


@register("deepseek", "AI", "deep reasoning sawal", usage=".deepseek <sawal>")
def cmd_deepseek(ctx: Context):
    prompt = ctx.arg.strip()
    if not prompt:
        return "Usage: .deepseek <sawal>"
    if (err := _need_key(ctx)):
        return err
    answer = ai.ask(
        ctx.cfg,
        prompt,
        system="Tum ek smart Hinglish assistant ho. Soch ke, point-wise, chhota jawab do.",
        max_tokens=500,
    )
    return answer or "❌ AI se jawab nahi aaya."


@register("summarize", "AI", "lambi baat ka summary", usage=".summarize <text>", aliases=["summary"])
def cmd_summarize(ctx: Context):
    text = ctx.arg.strip()
    if len(text) < 20:
        return "Thoda lamba text do: .summarize <text>"
    if (err := _need_key(ctx)):
        return err
    answer = ai.ask(
        ctx.cfg,
        "Is text ka 3-5 line me Hinglish summary do:\n\n" + text[:3000],
        system="Tum summary likhne wale assistant ho. Sirf summary do, faltu baat nahi.",
        max_tokens=300,
    )
    return answer or "❌ Summary nahi bana."


@register("aistatus", "AI", "AI setup check")
def cmd_aistatus(ctx: Context):
    if not ctx.cfg.ai_api_key:
        return "AI: off (AI_API_KEY missing)"
    return f"AI: on\nModel: {ctx.cfg.ai_model}\nBase: {ctx.cfg.ai_base_url}"
