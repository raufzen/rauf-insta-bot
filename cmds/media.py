"""Media commands: Instagram downloads, TTS, QR, screenshots, lyrics."""
from __future__ import annotations

import os
import re
import tempfile
import time

import requests

from .core import Context, register

HTTP_TIMEOUT = 20


def _tmp(ctx: Context, suffix: str) -> str:
    base = getattr(ctx.cfg, "temp_dir", "tmp") or "tmp"
    try:
        os.makedirs(base, exist_ok=True)
    except Exception:
        base = tempfile.gettempdir()
    return os.path.join(base, f"igbot_{int(time.time() * 1000)}_{os.getpid()}{suffix}")


def _cleanup(paths: list[str]) -> None:
    for p in paths:
        try:
            os.remove(p)
        except Exception:
            pass


def _download(url: str, ctx: Context, suffix: str) -> str | None:
    path = _tmp(ctx, suffix)
    try:
        r = requests.get(url, timeout=HTTP_TIMEOUT, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200 or not r.content:
            return None
        with open(path, "wb") as f:
            f.write(r.content)
        return path
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Instagram media
# ---------------------------------------------------------------------------
@register("ig", "Media", "Instagram post/reel download", usage=".ig <link>", aliases=["insta", "reel", "post"])
def cmd_ig(ctx: Context):
    url = ctx.arg.strip()
    if "instagram.com" not in url:
        return "Usage: .ig <instagram post/reel link>"
    try:
        pk = ctx.cl.media_pk_from_url(url)
        info = ctx.cl.media_info(pk)
    except Exception:
        return "❌ Post nahi mila (private ya link galat)."

    paths: list[str] = []
    try:
        mtype = int(getattr(info, "media_type", 1))
        if mtype == 1:
            paths.append(str(ctx.cl.photo_download(pk)))
        elif mtype == 2:
            paths.append(str(ctx.cl.video_download(pk)))
        elif mtype == 8:
            for res in list(getattr(info, "resources", []) or [])[:10]:
                rpk = str(getattr(res, "pk", ""))
                if not rpk:
                    continue
                if int(getattr(res, "media_type", 1)) == 2:
                    paths.append(str(ctx.cl.video_download(rpk)))
                else:
                    paths.append(str(ctx.cl.photo_download(rpk)))
        if not paths:
            return "❌ Media download nahi hua."
        cap = f"@{getattr(info.user, 'username', '')}: {(info.caption_text or '')[:120]}".strip()
        ok = ctx.bot.send_media(ctx.tid, paths, cap)
        return None if ok else "❌ Send nahi hua (limit?)."
    except Exception as e:
        ctx.bot.log.warning("ig download failed: %s", e)
        return "❌ Download fail ho gaya."
    finally:
        _cleanup(paths)


@register("story", "Media", "user ki story download", usage=".story <username>", group_only=False)
def cmd_story(ctx: Context):
    username = ctx.arg.strip().lstrip("@")
    if not username:
        return "Usage: .story <username>"
    try:
        uid = str(ctx.cl.user_id_from_username(username))
        stories = list(ctx.cl.user_stories(uid))
        if not stories:
            return f"❌ @{username} ki koi active story nahi."
        story = stories[-1]
        path = str(ctx.cl.story_download(story.pk))
        ok = ctx.bot.send_media(ctx.tid, [path], f"@{username} ki story")
        return None if ok else "❌ Send nahi hua."
    except Exception:
        return "❌ Story download fail (private account?)."


@register("pfp", "Media", "profile picture dekho", usage=".pfp <username>", aliases=["dp"])
def cmd_pfp(ctx: Context):
    username = ctx.arg.strip().lstrip("@")
    if not username:
        return "Usage: .pfp <username>"
    try:
        uid = str(ctx.cl.user_id_from_username(username))
        info = ctx.cl.user_info(uid)
        url = str(getattr(info, "profile_pic_url_hd", "") or getattr(info, "profile_pic_url", ""))
        if not url:
            return "❌ DP nahi mili."
        path = _download(url, ctx, ".jpg")
        if not path:
            return "❌ DP download fail."
        ok = ctx.bot.send_media(ctx.tid, [path], f"@{username}")
        return None if ok else "❌ Send nahi hua."
    except Exception:
        return "❌ User nahi mila."


# ---------------------------------------------------------------------------
# audio / images
# ---------------------------------------------------------------------------
@register("tts", "Media", "text ko voice note me bhejo", usage=".tts <text>")
def cmd_tts(ctx: Context):
    text = ctx.arg.strip()[:190]
    if not text:
        return "Usage: .tts <text>"
    lang = getattr(ctx.cfg, "tts_lang", "hi") or "hi"
    try:
        r = requests.get(
            "https://translate.google.com/translate_tts",
            params={"ie": "UTF-8", "q": text, "tl": lang, "client": "tw-ob"},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=HTTP_TIMEOUT,
        )
        if r.status_code != 200 or not r.content:
            return "❌ TTS fail (thoda chhota text try karo)."
        path = _tmp(ctx, ".mp3")
        with open(path, "wb") as f:
            f.write(r.content)
        ok = ctx.bot.send_media(ctx.tid, [path], "")
        _cleanup([path])
        return None if ok else "❌ Voice send nahi hua."
    except Exception:
        return "❌ TTS service down hai."


@register("qrimg", "Media", "QR ka image bhejo", usage=".qrimg <text>")
def cmd_qrimg(ctx: Context):
    text = ctx.arg.strip()
    if not text:
        return "Usage: .qrimg <text or link>"
    url = "https://api.qrserver.com/v1/create-qr-code/?size=500x500&data=" + requests.utils.quote(text)
    path = _download(url, ctx, ".png")
    if not path:
        return "❌ QR image nahi bani."
    ok = ctx.bot.send_media(ctx.tid, [path], "QR ready")
    _cleanup([path])
    return None if ok else "❌ Send nahi hua."


@register("ss", "Media", "website ka screenshot", usage=".ss https://example.com")
def cmd_ss(ctx: Context):
    url = ctx.arg.strip()
    if not url.startswith("http"):
        return "Usage: .ss https://example.com"
    shot = f"https://image.thum.io/get/width/900/crop/1200/{url}"
    path = _download(shot, ctx, ".jpg")
    if not path:
        return "❌ Screenshot nahi bana."
    ok = ctx.bot.send_media(ctx.tid, [path], url[:100])
    _cleanup([path])
    return None if ok else "❌ Send nahi hua."


@register("lyrics", "Media", "gaane ke lyrics", usage=".lyrics <song name>", aliases=["lyric"])
def cmd_lyrics(ctx: Context):
    q = ctx.arg.strip()
    if not q:
        return "Usage: .lyrics <song name>"
    try:
        sug = requests.get(
            "https://api.lyrics.ovh/suggest/" + requests.utils.quote(q), timeout=HTTP_TIMEOUT
        ).json()
        items = sug.get("data") or []
        if not items:
            return "❌ Song nahi mila."
        first = items[0]
        artist = first.get("artist", {}).get("name", "")
        title = first.get("title", "")
        r = requests.get(
            f"https://api.lyrics.ovh/v1/{requests.utils.quote(artist)}/{requests.utils.quote(title)}",
            timeout=HTTP_TIMEOUT,
        )
        lyrics = (r.json() or {}).get("lyrics", "").strip()
        if not lyrics:
            return "❌ Lyrics nahi mile."
        head = f"🎵 {title} — {artist}\n\n"
        return (head + lyrics)[:1500]
    except Exception:
        return "❌ Lyrics service down hai."


@register("play", "Media", "song download (mp3)", usage=".play <song name>", aliases=["song"])
def cmd_play(ctx: Context):
    q = ctx.arg.strip()
    if not q:
        return "Usage: .play <song name>"
    try:
        import yt_dlp  # optional dependency
    except Exception:
        return "❌ yt-dlp install nahi hai. Panel pe: pip install yt-dlp"
    path_base = _tmp(ctx, "")
    outtmpl = path_base + ".%(ext)s"
    try:
        opts = {
            "format": "best[ext=mp4]/best",
            "outtmpl": outtmpl,
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "default_search": "ytsearch1",
            "max_filesize": 25 * 1024 * 1024,
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(q, download=True)
            if info.get("entries"):
                info = info["entries"][0]
            path = ydl.prepare_filename(info)
        if not os.path.exists(path):
            return "❌ Song download nahi hua."
        ok = ctx.bot.send_media(ctx.tid, [path], f"🎵 {info.get('title', q)[:80]}")
        _cleanup([path])
        return None if ok else "❌ Send nahi hua."
    except Exception:
        return "❌ Song nahi mila ya download fail."
