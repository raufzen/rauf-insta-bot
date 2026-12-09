# Instagram AI Bot (@rauf) 🤖

A self-hosted Instagram bot for **DMs + groups**, with 100+ commands, AI replies, group moderation, welcome/goodbye messages, economy games and media tools.

Built with [instagrapi](https://github.com/subzeroid/instagrapi), Python 3.12 and any OpenAI-compatible AI API (Gemini, OpenAI, Groq, OpenRouter, DeepSeek, local Ollama…).

```
🤖 DM me: .help
👥 Group me: .rules | .warn @user gaali | .tagall
🧠 AI: .ai kya haal hai
```

---

## Features

| Area | What it does |
|---|---|
| **DM auto-reply** | Short, human-style Hinglish replies. No "As an AI…" tone. |
| **AI commands** | `.ai`, `.deepseek`, `.summarize` — any OpenAI-compatible provider. |
| **Group manager** | Welcome on join, goodbye on leave, rules, admin list, member list. |
| **Moderation** | Warnings (auto-remove at limit), bad-word filter, anti-link, anti-spam. |
| **`@rauf` prefix** | Every command works with `.` **or** `@rauf` — e.g. `@rauf ping`. |
| **Economy** | XP per message, coins, daily reward, slots, leaderboards. |
| **Games** | Math quiz, hangman, trivia — answers are detected automatically, winner gets coins. |
| **Media** | Download Instagram post/reel/carousel, stories, profile pictures, songs; TTS voice notes, QR images, website screenshots, lyrics. |
| **Tools** | Calculator, weather, news, translate, dictionary, short URL, password generator, hashing, base64, notes, reminders, AFK, to-do. |
| **Owner controls** | `.off` / `.on` (pause bot), `.remove`, `.broadcast`, `.limits`, `.autoread`. |
| **Safety** | Session file save (no re-login), 2FA TOTP support, daily action limits, automatic cooldown on rate-limit, command rate limit (6 / 10 s per user). |

---

## Quick start (panel / VPS)

Requires **Python 3.12** (instagrapi does not support 3.13+ yet).

```bash
git clone https://github.com/raufzen/rauf-insta-bot.git
cd rauf-insta-bot

python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
nano .env          # IG_SESSION_ID + AI_API_KEY bharo

python bot.py --check   # login + AI test
python bot.py           # start
```

### Docker

```bash
cp .env.example .env
nano .env
docker compose up -d --build
docker compose logs -f
```

`data/` volume me `session.json` aur `state.db` save rehte hain — restart pe dobara login nahi karna padta.

---

## Getting `IG_SESSION_ID`

1. Browser me Instagram kholo aur login karo.
2. `F12` → **Application** → **Cookies** → `https://www.instagram.com`
3. `sessionid` ki value copy karo → `.env` me `IG_SESSION_ID=` ke aage paste.

Optional: `IG_USERNAME` + `IG_PASSWORD` (aur 2FA ke liye `IG_2FA_SECRET`) — password login fallback hai.

> ⚠️ `sessionid` password ke barabar hai. Kabhi GitHub pe, screenshot me ya kisi ke saath share mat karo. `.env` already `.gitignore` me hai.

---

## Configuration (`.env`)

| Variable | Default | Description |
|---|---|---|
| `IG_SESSION_ID` | — | Instagram `sessionid` cookie |
| `IG_USERNAME` / `IG_PASSWORD` | — | Optional password login |
| `IG_2FA_SECRET` | — | TOTP secret (authenticator app) |
| `IG_PROXY` | — | `http://user:pass@host:port` |
| `POLL_SECONDS` | `60` | Kitne second me naye messages check kare |
| `HANDLE_GROUPS` / `HANDLE_DMS` | `true` | Groups / DMs handle karna |
| `ADMIN_USERNAMES` | — | In users ke paas owner powers (comma separated) |
| `AI_BASE_URL` | Gemini | OpenAI-compatible endpoint |
| `AI_API_KEY` | — | AI provider key |
| `AI_MODEL` | `gemini-3.5-flash-lite` | Model name |
| `REPLY_COOLDOWN_SECONDS` | `45` | Same chat me minimum gap |
| `SEND_DELAY_MIN/MAX` | `2/5` | Random human-like delay |
| `LIMIT_DMS` | `300` | Daily DM cap |
| `LIMIT_DOWNLOADS` | `100` | Daily media cap |
| `COOLDOWN_MINUTES` | `30` | Rate-limit par kitni der ruke |
| `AUTO_READ` | `true` | Messages auto-seen |
| `TEMP_DIR` | `tmp` | Media temp folder |
| `TTS_LANG` | `hi` | Voice note language |

Full list: [`.env.example`](.env.example)

---

## Commands

Prefix: `.` ya `@rauf` — dono chalte hain.
Poori list Instagram me: `.help` · category: `.help Fun`

<details>
<summary><b>General (14)</b></summary>

`help` `menu` `ping` `alive` `status` `uptime` `about` `owner` `id` `whoami` `time` `date` `stats` `health` `serverinfo`
</details>

<details>
<summary><b>Group (16)</b></summary>

`groupinfo` `members` `admins` `tagall` `tag` `rules` `setrules` `welcome` `setwelcome` `goodbye` `setgoodbye` `enable` `disable` `settings` `poll` `groupstats`
</details>

<details>
<summary><b>Moderation (7)</b></summary>

`warn` `warnings` `resetwarn` `setwarnlimit` `antilink` `antispam` `badword` (add / del / list)

Warning limit cross hone par user ko group se remove kiya jaa sakta hai (`ALLOW_REMOVE_COMMAND`).
</details>

<details>
<summary><b>Fun & games (23)</b></summary>

`8ball` `truth` `dare` `ship` `compliment` `insult` `joke` `shayari` `quote` `fact` `trivia` `rate` `vibe` `roll` `coinflip` `choose` `reverse` `wordcount` `case` `mathquiz` `hangman` `guess` `stopgame`

`mathquiz`, `hangman` aur `trivia` ka jawab group me likhne par bot khud detect karta hai aur coins + XP deta hai.
</details>

<details>
<summary><b>Economy (7)</b></summary>

`rank` `top` `daily` `wallet` `slots` `give` `richlist`

Har message par automatic XP milta hai.
</details>

<details>
<summary><b>Tools (23)</b></summary>

`calc` `calcpercent` `translate` `weather` `news` `define` `shorturl` `qr` `password` `uuid` `base64` `hash` `jsonformat` `random` `helpsearch` `spellcheck` `remind` `reminderlist` `cancelreminder` `note` `todo` `afk` `back`
</details>

<details>
<summary><b>Media (8)</b></summary>

`ig <link>` → post / reel / carousel download
`story <user>` → story
`pfp <user>` → profile picture
`play <song>` → song download (yt-dlp)
`tts <text>` → voice note
`qrimg <text>` → QR image
`ss <url>` → website screenshot
`lyrics <song>` → lyrics
</details>

<details>
<summary><b>AI (4)</b></summary>

`ai` / `gpt` / `gemini` `deepseek` `summarize` `aistatus`
</details>

<details>
<summary><b>Owner (6)</b></summary>

`off` `on` `remove` `broadcast` `limits` `autoread`
</details>

### Examples

```
.calc 25*4+10
.warn @rahul gaali
.antilink on
.tagall Aaj meeting 9 baje
.ig https://www.instagram.com/reel/xxxx/
.tts Namaste bhai, kaise ho
.remind 30m doodh lena
.ai aaj ka mausam kaisa hai
```

---

## Project structure

```
bot.py              main loop: DMs, groups, moderation, AFK, reminders
config.py           .env parsing
ai.py               OpenAI-compatible AI client
messages.py         Hinglish reply templates
storage.py          SQLite settings / economy / state
limits.py           daily limits + rate-limit cooldown
cmds/
  core.py           registry, permissions, dispatch, help
  general.py        info commands
  group.py          welcome, goodbye, rules, members, polls
  moderation.py     warnings, anti-link, anti-spam, bad-words
  fun.py            jokes, shayari, trivia, 8ball
  games.py          math quiz + hangman with answer detection
  economy.py        XP, coins, slots, leaderboards
  tools.py          calculator, weather, notes, reminders, todo
  media.py          ig / story / pfp / tts / qr / screenshot / lyrics / play
  ai_cmds.py        .ai / .deepseek / .summarize
  owner.py          off / on / remove / broadcast / limits
tests/              offline test suite (no network needed)
```

Run tests:

```bash
python3 tests/test_commands.py
```

---

## Notes

- **Private / low-trust accounts:** Instagram may ask for verification on a new IP. Use a clean residential proxy (`IG_PROXY`) if you run it on a server.
- **Rate limits:** start low. Defaults are conservative; don't raise them for a new account.
- **Two bots at once:** don't run this bot and another automation on the same account — replies will double.
- **Terms of Service:** automation is against Instagram's ToS. Use on your own account, at your own risk.

---

## License

MIT — do whatever you want, no warranty.
