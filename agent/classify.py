"""Read what a chat message means: stop, paid, next month, unclear, language, price.

Plain keyword/regex rules, English and Hinglish. When a message only half-matches
a stop or a "later", it is treated as unclear, and the decision engine gives
the chat to Karan (rule 11) instead of guessing.
"""

import re

# Rule 9: the lead asks us to stop messaging. Any language or form.
STOP_PATTERNS = [
    r"\b(do\s*n[o']?t|dont|pls\s+don'?t|please\s+don'?t)\s+(message|msg|text|contact|call)\b",
    r"\bno\s+more\s+(msgs?|messages?|texts?)\b",
    r"\bstop\s+(messaging|msging|texting|sending|contacting)\b",
    r"\bstop\s+(the\s+)?(msgs?|messages?)\b",
    r"\bunsubscribe\b",
    r"\bleave\s+me\s+alone\b",
    r"\bremove\s+my\s+number\b",
    r"\b(msg|msgs|message|messages|sms)\s+(mat|na)\s+(karo|karna|bhejo|bhejna)\b",
    r"\bmat\s+(bhejo|karo\s+msg|karo\s+message)\b",
    r"\b(band|bandh)\s+karo\b",
    r"\b(messages?|msgs?)\s+(band|bandh)\b",
]

# Rule 10: the lead has paid us money. Must be a statement, not a question about paying.
PAID_LEAD_PATTERNS = [
    r"\b(advance|payment|amount|money|balance)\s+(paid|sent|done|transferred)\b",
    r"\bpaid\b",
    r"\b(payment|paisa|paise|advance)\s+(bhej|kar)\s*(diya|diye|di)\b",
    r"\btransferred\b",
]
PAID_NEGATION = r"\b(not|haven'?t|havent|didn'?t|didnt|never|nahi|nahin)\b[^.?!]{0,20}\b(paid|pay|transfer)"
PAID_US_PATTERNS = [
    r"\bpayment\s+received\b",
    r"\b(advance|payment)\s+(mil\s+gaya|mila|aa\s+gaya)\b",
    r"\breceived\s+(the\s+)?(advance|payment)\b",
]

# Rule 13: the lead asks us to come back next month.
NEXT_MONTH_PATTERNS = [
    r"\bnext\s+month\b",
    r"\bagle\s+(mahine|month)\b",
    r"\bnext\s+mahine\b",
]

# Rule 11: a postponement or brush-off that is not clearly a stop or "next month".
UNCLEAR_PATTERNS = [
    r"\bnot\s+now\b",
    r"\bleave\s+it\b",
    r"\bmaybe\s+later\b",
    r"\blater\b",
    r"\babhi\s+(nahi|nahin|mat)\b",
    r"\bbaad\s+(me|mein)\s+(dekhte|batata|bataunga|karte)\b",
    r"\b(will|let\s+me)\s+think\b",
    r"\bsochta\b",
    r"\bnot\s+sure\b",
]

HINGLISH_MARKERS = {
    "hai", "hain", "ka", "ki", "ke", "kya", "kitna", "kitne", "chahiye", "bhai", "yaar",
    "karo", "karna", "karni", "karte", "karein", "nahi", "nahin", "mat", "aur", "bas",
    "theek", "thik", "mahine", "agle", "lagega", "hoga", "wala", "wale", "wali", "sakte",
    "bana", "bhi", "pe", "mujhe", "mera", "mere", "ye", "yeh", "abhi", "baad", "diya",
    "sirf", "kaam", "raha", "rahi", "hone", "dikhega", "kab", "kaise", "kyun", "acha",
    "accha", "haan", "bolo", "batao", "dekha", "bhejo", "bhej", "doon", "dena", "lena",
}

PRICE_RE = re.compile(r"₹\s?\d[\d,]*(?:\s*(?:to|-|–)\s*₹\s?\d[\d,]*)?")


def _any(patterns, text: str) -> bool:
    t = text.lower()
    return any(re.search(p, t) for p in patterns)


def is_stop_request(text: str) -> bool:
    return _any(STOP_PATTERNS, text)


def says_paid(text: str, frm: str) -> bool:
    t = text.lower()
    if frm == "us":
        return _any(PAID_US_PATTERNS, t)
    if re.search(PAID_NEGATION, t):
        return False
    return _any(PAID_LEAD_PATTERNS, t)


def asks_next_month(text: str) -> bool:
    return _any(NEXT_MONTH_PATTERNS, text)


def is_unclear(text: str) -> bool:
    """A 'not now / leave it / later' without a clear stop or a month."""
    return _any(UNCLEAR_PATTERNS, text) and not is_stop_request(text) and not asks_next_month(text)


def hinglish_score(text: str) -> int:
    words = set(re.findall(r"[a-z]+", text.lower()))
    return len(words & HINGLISH_MARKERS)


def detect_language(lead_texts: list[str], our_texts: list[str]) -> str:
    """'hinglish' or 'english', from the lead's own words first, then ours."""
    score = sum(hinglish_score(t) for t in lead_texts)
    if score >= 2:
        return "hinglish"
    if score == 1 and sum(hinglish_score(t) for t in our_texts) >= 2:
        return "hinglish"
    return "english"


def find_price(text: str) -> str | None:
    m = PRICE_RE.search(text)
    return m.group(0).replace("₹ ", "₹") if m else None
