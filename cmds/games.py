"""Group games that continue across messages: math quiz + hangman."""
from __future__ import annotations

import random
import re
import time

from .core import Context, register
from .economy import _get, _save

GAME_NS = "game"
GAME_TTL = 10 * 60

HANGMAN_WORDS = [
    "apple", "tiger", "india", "mango", "cricket", "school", "friend", "garden",
    "monkey", "orange", "rocket", "silver", "summer", "winter", "yellow",
]

HANGMAN_ART = [
    "\n  +---+\n  |   |\n      |\n      |\n      |\n      |\n=========",
    "\n  +---+\n  |   |\n  O   |\n      |\n      |\n      |\n=========",
    "\n  +---+\n  |   |\n  O   |\n  |   |\n      |\n      |\n=========",
    "\n  +---+\n  |   |\n  O   |\n /|   |\n      |\n      |\n=========",
    "\n  +---+\n  |   |\n  O   |\n /|\\  |\n      |\n      |\n=========",
    "\n  +---+\n  |   |\n  O   |\n /|\\  |\n /    |\n      |\n=========",
    "\n  +---+\n  |   |\n  O   |\n /|\\  |\n / \\  |\n      |\n=========",
]


def _state(ctx: Context) -> dict | None:
    data = ctx.store.get_json(GAME_NS, ctx.tid, None)
    if not isinstance(data, dict):
        return None
    if time.time() - float(data.get("at", 0)) > GAME_TTL:
        ctx.store.delete(GAME_NS, ctx.tid)
        return None
    return data


def _award(ctx: Context, coins: int, xp: int) -> None:
    data = _get(ctx.store, ctx.user_id)
    data["name"] = ctx.username
    data["coins"] += coins
    data["xp"] += xp
    _save(ctx.store, ctx.user_id, data)


def _hangman_view(state: dict) -> str:
    word = state["word"]
    guessed = set(state.get("guessed", []))
    shown = " ".join(c if c in guessed else "_" for c in word)
    wrong = [c for c in guessed if c not in word]
    lives = int(state.get("lives", 6))
    art = HANGMAN_ART[min(6 - lives, 6)]
    return f"{art}\n\nWord: {shown}\nGalti: {', '.join(wrong) or 'none'}\nLives: {lives}\nLetter guess karo (.guess a)"


@register("mathquiz", "Fun", "math ka sawal, sahi jawab pe coins", aliases=["quizmath"])
def cmd_mathquiz(ctx: Context):
    a, b = random.randint(11, 99), random.randint(2, 20)
    op = random.choice(["+", "-", "*"])
    if op == "+":
        ans = a + b
    elif op == "-":
        ans = a - b
    else:
        ans = a * b
    ctx.store.set_json(
        GAME_NS,
        ctx.tid,
        {"type": "math", "q": f"{a} {op} {b}", "ans": str(ans), "at": time.time()},
    )
    return f"🧮 {a} {op} {b} = ?\nSahi jawab pe coins milenge. 10 min me answer karo."


@register("hangman", "Fun", "hangman game", aliases=["hm"])
def cmd_hangman(ctx: Context):
    word = random.choice(HANGMAN_WORDS)
    state = {"type": "hangman", "word": word, "guessed": [], "lives": 6, "at": time.time()}
    ctx.store.set_json(GAME_NS, ctx.tid, state)
    return "🎮 HANGMAN\n" + _hangman_view(state)


@register("guess", "Fun", "hangman letter guess", usage=".guess a", group_only=True)
def cmd_guess(ctx: Context):
    state = _state(ctx)
    if not state or state.get("type") != "hangman":
        return "Pehle .hangman se game shuru karo."
    letter = ctx.arg.strip().lower()[:1]
    if not letter.isalpha():
        return "Ek letter bhejo: .guess a"
    return _hangman_step(ctx, state, letter)


@register("stopgame", "Fun", "game band karo", aliases=["endgame"])
def cmd_stopgame(ctx: Context):
    ctx.store.delete(GAME_NS, ctx.tid)
    return "🛑 Game band."


def _hangman_step(ctx: Context, state: dict, letter: str) -> str:
    guessed = set(state.get("guessed", []))
    word = state["word"]
    if letter in guessed:
        return "Yeh letter pehle se guess hai."
    guessed.add(letter)
    if letter not in word:
        state["lives"] = int(state.get("lives", 6)) - 1
    state["guessed"] = sorted(guessed)
    state["at"] = time.time()

    if all(c in guessed for c in word):
        ctx.store.delete(GAME_NS, ctx.tid)
        _award(ctx, 100, 30)
        return f"🎉 @{ctx.username} jeet gaya! Word tha: {word}\n+100 coins, +30 XP"

    if int(state["lives"]) <= 0:
        ctx.store.delete(GAME_NS, ctx.tid)
        return f"💀 Game over! Word tha: {word}"

    ctx.store.set_json(GAME_NS, ctx.tid, state)
    return _hangman_view(state)


def check_answer(ctx: Context) -> str | None:
    """Called on every non-command group message: math answer / hangman letter."""
    text = (ctx.text or "").strip()
    if not text or text.startswith((".", "@rauf", "!")):
        return None
    state = _state(ctx)
    if not state:
        return None

    if state.get("type") == "math":
        m = re.search(r"-?\d+", text.replace(",", ""))
        if m and m.group(0) == str(state.get("ans")):
            ctx.store.delete(GAME_NS, ctx.tid)
            _award(ctx, 50, 15)
            return f"✅ @{ctx.username} sahi jawab! {state.get('q')} = {state['ans']}\n+50 coins, +15 XP"
        return None

    if state.get("type") == "trivia":
        norm = re.sub(r"[^a-z0-9]", "", text.lower())
        ans = re.sub(r"[^a-z0-9]", "", str(state.get("ans", "")).lower())
        if norm and ans and norm == ans:
            ctx.store.delete(GAME_NS, ctx.tid)
            _award(ctx, 40, 10)
            return f"✅ @{ctx.username} sahi! Jawab: {state.get('ans')}\n+40 coins, +10 XP"
        return None

    if state.get("type") == "hangman":
        letter = text.lower()
        if len(letter) == 1 and letter.isalpha():
            return _hangman_step(ctx, state, letter)
        if letter == state["word"]:
            ctx.store.delete(GAME_NS, ctx.tid)
            _award(ctx, 100, 30)
            return f"🎉 @{ctx.username} ne pura word bola: {state['word']}\n+100 coins, +30 XP"
    return None
