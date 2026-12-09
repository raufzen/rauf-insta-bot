"""Fun commands (offline, no API needed)."""
from __future__ import annotations

import hashlib
import random
import re

from .core import Context, pick, register

TRUTHS = [
    "Aapki sabse badi galti kya thi jo aaj tak yaad hai?",
    "Aapne last kis se jhooth bola tha?",
    "Aapka secret crush kaun hai?",
    "Aapne kabhi kisi ka message padh ke ignore kiya hai?",
    "Aapki sabse embarrassing habit kya hai?",
    "Aapne last baar kab roya tha aur kyun?",
    "Aapke phone me sabse zyada time kaunsi app pe jata hai?",
    "Aapne kabhi kisi ko jealous karne ke liye kuch kiya hai?",
    "Aapke life ka sabse bada regret kya hai?",
    "Aapne kabhi kisi ka dil to kabhi nahi toda?",
]

DARES = [
    "Apni profile pic change karke 10 minute rakho 😈",
    "Apne last chat ka screenshot bhejo (naam hide karke).",
    "Ek shayari likho aur yahan bhejo.",
    "Apne favourite person ko 'miss you' likho.",
    "Voice note me apna favourite gaana gao.",
    "Apni gallery ki 3rd photo bhejo.",
    "Ek compliment do jispe aapko sabse zyada pasand hai.",
    "Apne crush ke naam ka pehla letter batao.",
    "10 push-ups karo aur batao.",
    "Apni phone wallpaper screen share karo.",
]

COMPLIMENTS = [
    "aapki smile sach me kisi ka din bana deti hai",
    "aap bahut sweet ho, bina effort ke",
    "aapki vibe hi alag level ki hai",
    "aap jitne acche ho utna hi humble bhi ho",
    "aapki baatein sunke maza aata hai",
    "aap sach me ekdum gem ho",
]

INSULTS = [
    "aapki logic science se alag universe me rehti hai",
    "aap itne slow ho ki WiFi bhi aapse speed maangta hai",
    "aapki knowledge Google se bhi zyada hidden hai",
    "aap professor ho — bore karne ke professor",
    "aapki acting dekh ke emoji bhi sharma jate hain",
]

JOKES = [
    "Teacher: Tum itni der se kyun aaye? Student: Sir, aapne hi to kaha tha safe driving is important.",
    "Wife: Aap mujhe kitna pyar karte ho? Husband: Google Maps se bhi zyada, kabhi bhatakta nahi.",
    "Doctor: Aapko roz subah 5 km daudna hai. Patient: Doctor sahab, main Delhi me rehta hoon, door se hi daudta hoon.",
    "Boss: Computer itni der se kyun on nahi kiya? Employee: Sir, startup time itna hi hai.",
    "Pappu: Mujhe neend nahi aa rahi. Friend: Count sheep. Pappu: Maine count kiye, ab unka shepherd dhoondh raha hoon.",
    "Exam me question: 2 + 2 kya hai? Student: Itne simple sawaal pe itne marks?",
    "Sardar: Main 3 saal se gym jaa raha hoon. Friend: Toh body kyun nahi bani? Sardar: Main gate se dekh ke aata hoon.",
    "Wife: Aap mujhe surprise kab doge? Husband: Main aaj ghar jaldi aaunga. Wife: Yeh surprise hai?",
]

SHAYARI = [
    "Chaand ko dekh ke tera khayal aa gaya,\nDil ne kaha ki ek aur baar tumhe yaad kar liya.",
    "Mohabbat me shartein nahi hoti,\nBas ek dil chahiye jo sachcha ho.",
    "Tumhari muskurahat pe likh diya hai dil ne,\nKi har subah tumse shuru ho.",
    "Zindagi me kuch log aise hote hain,\nJo bina kuch kahe sab kuch samajh jate hain.",
    "Raat ki khamoshi me ek awaaz aati hai,\nTumhari yaad ban ke dil ke paas aati hai.",
]

QUOTES = [
    "Koshish karne walon ki kabhi haar nahi hoti. — Hindi proverb",
    "Aap waqt bhi ho aur waqt ki zaroorat bhi.",
    "Jo mil gaya usme khush raho, jo chahiye uske liye mehnat karo.",
    "Dil se kiya hua kaam kabhi waste nahi jata.",
    "Har subah ek naya mauka hoti hai.",
]

FACTS = [
    "Octopus ke 3 dil hote hain.",
    "Honey kabhi kharab nahi hota — 3000 saal purana honey bhi khaya ja sakta hai.",
    "Duniya ka sabse bada desert Antarctica hai (cold desert).",
    "Bananas asal me berries hain, aur strawberries nahi.",
    "Ek din me aapke dil ki dhadkan lagbhag 1 lakh baar hoti hai.",
    "Lightning Earth pe 1 second me 100 baar tak gir sakti hai.",
    "Aapki body ke bacteria ki sankhya cells se zyada hai.",
]

TRIVIA = [
    ("Bharat ki rajdhani kaun si hai?", "delhi"),
    ("2 + 2 x 2 kitna hota hai?", "6"),
    ("Sabse bada planet kaunsa hai?", "jupiter"),
    ("Taj Mahal kis sheher me hai?", "agra"),
    ("Ek saal me kitne mahine hote hain?", "12"),
    ("Water ka chemical formula kya hai?", "h2o"),
    ("Sabse tez land animal kaunsa hai?", "cheetah"),
    ("Instagram ke founder kaun the? (ek naam)", "kevin"),
]

EIGHT_BALL = [
    "Haan bilkul.",
    "Nahi, aisa nahi hoga.",
    "Ho sakta hai, try karo.",
    "Abhi time nahi hai.",
    "Definitely haan 😎",
    "Mujhe nahi lagta.",
    "Sochne ki zaroorat hai.",
    "Bilkul pakka nahi.",
    "Aapka dil sahi keh raha hai.",
]


@register("8ball", "Fun", "8ball se jawab lo", usage=".8ball <sawal>", aliases=["eightball"])
def cmd_8ball(ctx: Context):
    if not ctx.arg.strip():
        return "Sawal bhi likho: .8ball kya main pass hounga?"
    return "🎱 " + pick(EIGHT_BALL)


@register("truth", "Fun", "truth question")
def cmd_truth(ctx: Context):
    return "😳 TRUTH: " + pick(TRUTHS)


@register("dare", "Fun", "dare do")
def cmd_dare(ctx: Context):
    return "😈 DARE: " + pick(DARES)


@register("ship", "Fun", "do naam ka match", usage=".ship @a @b", aliases=["couple"])
def cmd_ship(ctx: Context):
    parts = ctx.args()
    a = parts[0].lstrip("@") if parts else ctx.username
    b = parts[1].lstrip("@") if len(parts) > 1 else "kisi"
    h = int(hashlib.sha1(f"{a}:{b}".lower().encode()).hexdigest(), 16)
    pct = h % 101
    bar = "❤️" * (pct // 10) + "🤍" * (10 - pct // 10)
    verdict = "Perfect jodi!" if pct >= 80 else "Thoda effort chahiye." if pct >= 50 else "Dost hi rehna behtar."
    return f"💞 {a} + {b}\n{bar}\n{pct}% match — {verdict}"


@register("compliment", "Fun", "compliment do", usage=".compliment [@user]")
def cmd_compliment(ctx: Context):
    who = (ctx.args() or [""])[0].lstrip("@") or "aap"
    return f"💖 {who}, " + pick(COMPLIMENTS) + "."


@register("insult", "Fun", "light insult", usage=".insult [@user]")
def cmd_insult(ctx: Context):
    who = (ctx.args() or [""])[0].lstrip("@") or "aap"
    return f"😅 {who}, " + pick(INSULTS) + ". (mazak hai bhai)"


@register("joke", "Fun", "ek joke suno", aliases=["jokes"])
def cmd_joke(ctx: Context):
    return "😂 " + pick(JOKES)


@register("shayari", "Fun", "shayari suno", aliases=["poetry"])
def cmd_shayari(ctx: Context):
    return "🌙 " + pick(SHAYARI)


@register("quote", "Fun", "motivational quote")
def cmd_quote(ctx: Context):
    return "✨ " + pick(QUOTES)


@register("fact", "Fun", "random fact", aliases=["facts"])
def cmd_fact(ctx: Context):
    return "🧠 " + pick(FACTS)


@register("trivia", "Fun", "trivia sawal", aliases=["quiz"])
def cmd_trivia(ctx: Context):
    import time as _t

    q, ans = pick(TRIVIA)
    ctx.store.set_json(
        "game", ctx.tid, {"type": "trivia", "q": q, "ans": ans, "at": _t.time()}
    )
    return f"❓ {q}\nSahi jawab likho — coins milenge."


@register("rate", "Fun", "kisi cheez ko rate karo", usage=".rate <text>")
def cmd_rate(ctx: Context):
    text = ctx.arg.strip()
    if not text:
        return "Usage: .rate <text>"
    pct = int(hashlib.md5(text.lower().encode()).hexdigest(), 16) % 101
    return f"⭐ {text}: {pct}/100"


@register("vibe", "Fun", "aaj ki vibe", usage=".vibe [@user]")
def cmd_vibe(ctx: Context):
    who = (ctx.args() or [""])[0].lstrip("@") or ctx.username
    vibes = ["positive ✨", "thoda lazy 😴", "full energy ⚡", "mysterious 🌙", "chill 😎", "romantic ❤️"]
    return f"🔮 {who} ki vibe aaj: {pick(vibes)}"


@register("roll", "Fun", "dice roll", usage=".roll [sides]")
def cmd_roll(ctx: Context):
    sides = ctx.arg.strip()
    n = int(sides) if sides.isdigit() and 2 <= int(sides) <= 1000 else 6
    return f"🎲 {random.randint(1, n)} (1-{n})"


@register("coinflip", "Fun", "head ya tail", aliases=["flip"])
def cmd_coinflip(ctx: Context):
    return "🪙 " + random.choice(["Heads", "Tails"])


@register("choose", "Fun", "options me se chuno", usage=".choose tea | coffee | juice")
def cmd_choose(ctx: Context):
    opts = [o.strip() for o in re.split(r"[|,]", ctx.arg) if o.strip()]
    if len(opts) < 2:
        return "Usage: .choose option1 | option2"
    return "✅ " + random.choice(opts)


@register("reverse", "Fun", "text ulta karo", usage=".reverse <text>")
def cmd_reverse(ctx: Context):
    return (ctx.arg or "")[::-1] or "Usage: .reverse <text>"


@register("wordcount", "Fun", "words gino", usage=".wordcount <text>")
def cmd_wordcount(ctx: Context):
    text = ctx.arg.strip()
    words = len(text.split())
    return f"📝 {words} words, {len(text)} characters."


@register("case", "Fun", "text ka case badlo", usage=".case upper|lower|title <text>")
def cmd_case(ctx: Context):
    parts = ctx.arg.split(None, 1)
    if len(parts) < 2:
        return "Usage: .case upper|lower|title <text>"
    mode, text = parts[0].lower(), parts[1]
    if mode == "upper":
        return text.upper()
    if mode == "lower":
        return text.lower()
    if mode == "title":
        return text.title()
    return "Mode: upper, lower, title"
