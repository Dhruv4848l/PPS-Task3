"""Message templates (followup_rules.md, rules 14-19). No LLM.

- FU1: short check-in on our last message. With a price: ask if it works + offer a short call.
- FU2: one useful point (how we work) + offer a call.
- FU3: last message, polite close, "message any time".
- C:   come-back. They asked us to come back this month; is now a good time?
Every message is short, in the lead's style (English or Hinglish), and signed.
check_message() blocks anything long, unsigned, or that promises profit,
accuracy or a delivery date. The runner turns a blocked message into HUMAN.
"""

import re

from agent.decide import Decision

SIGNATURE = "Karan, Kestrel Code Labs"
MAX_LEN = 300

# (kind, language) -> variants. The first variant not already sent in the chat is used.
TEMPLATES = {
    ("1p", "english"): [
        "Hi {name}, following up on my last message. Does the {price} quote work for you? "
        "Happy to do a short call to go over it.",
        "Hi {name}, quick check on the {price} quote. Does it work for you? "
        "We can do a short call if that helps.",
    ],
    ("1p", "hinglish"): [
        "Hi {name}, {price} wala quote kaisa laga? Chaho to ek short call pe baat kar lete hain.",
        "Hi {name}, {price} ka quote theek lag raha hai? Ek chhoti call kar lein?",
    ],
    ("1", "english"): [
        "Hi {name}, just checking in on my last message. Any questions? "
        "Happy to do a short call.",
        "Hi {name}, following up on my last note. Let me know if you have any questions.",
    ],
    ("1", "hinglish"): [
        "Hi {name}, mere last message pe check kar raha tha. Koi sawaal ho to batao, "
        "chaho to short call kar lete hain.",
        "Hi {name}, bas check kar raha tha, mera last message dekha? Koi sawaal ho to batao.",
    ],
    ("2", "english"): [
        "Hi {name}, one thing that helps: we first write a short spec you confirm, and you "
        "test the script on your own chart before paying the balance. Shall we do a quick call?",
        "Hi {name}, a quick note on how we work: short spec first, then the build, and you test "
        "it yourself before the balance. Want to talk it over on a call?",
    ],
    ("2", "hinglish"): [
        "Hi {name}, ek kaam ki baat: hum pehle short spec banate hain jo aap confirm karte ho, "
        "aur balance se pehle aap khud apne chart pe test kar lete ho. Ek quick call karein?",
        "Hi {name}, humara tareeka simple hai: pehle spec, phir build, aur balance se pehle "
        "aap test karte ho. Call pe baat karein?",
    ],
    ("3", "english"): [
        "Hi {name}, this is my last note on this. No pressure at all. "
        "Whenever you're ready, message us any time.",
        "Hi {name}, I'll stop following up here. If you want to pick this up later, "
        "message us any time.",
    ],
    ("3", "hinglish"): [
        "Hi {name}, is baare mein yeh mera last message hai. Koi pressure nahi, "
        "jab bhi ready ho, kabhi bhi message kar dena.",
        "Hi {name}, main yahin follow-up band kar raha hoon. Baad mein karna ho to "
        "kabhi bhi message karna.",
    ],
    ("C", "english"): [
        "Hi {name}, you asked us to check back this month. Is now a good time to pick this up?",
    ],
    ("C", "hinglish"): [
        "Hi {name}, aapne kaha tha is mahine baat karte hain. Kya ab aage badhne ka sahi time hai?",
    ],
}

BANNED = [
    r"\bprofit", r"\bguarantee", r"\baccura", r"\bdeliver", r"\bassured\b",
    r"\b\d+\s*(day|days|din|week|weeks|hafte)\b", r"\bby\s+(mon|tue|wed|thu|fri|sat|sun)",
    r"\b(fix|pakka)\s+(return|munafa)\b", r"\bwin\s*rate\b", r"\b100\s*%",
]


class MessageError(ValueError):
    pass


def check_message(text: str) -> None:
    if len(text) > MAX_LEN:
        raise MessageError(f"message too long ({len(text)} > {MAX_LEN} chars)")
    if not text.endswith(SIGNATURE):
        raise MessageError("message is not signed")
    body = text.lower()
    for p in BANNED:
        if re.search(p, body):
            raise MessageError(f"message makes a promise it must not make ({p})")


def _kind(d: Decision) -> str:
    if d.followup_no == "1" and d.context.get("price"):
        return "1p"
    return d.followup_no


def write_message(d: Decision) -> str:
    lang = d.context.get("language", "english")
    variants = TEMPLATES.get((_kind(d), lang))
    if not variants:
        raise MessageError(f"no template for follow-up {d.followup_no!r} in {lang}")
    name = d.context.get("first_name") or "there"
    earlier = {t.strip().lower() for t in d.context.get("our_texts", [])}
    body = None
    for v in variants:
        candidate = v.format(name=name, price=d.context.get("price") or "")
        if f"{candidate} - {SIGNATURE}".lower() not in earlier and candidate.lower() not in earlier:
            body = candidate
            break
    if body is None:
        raise MessageError("every template variant was already sent to this lead")
    text = f"{body} - {SIGNATURE}"
    check_message(text)
    return text
