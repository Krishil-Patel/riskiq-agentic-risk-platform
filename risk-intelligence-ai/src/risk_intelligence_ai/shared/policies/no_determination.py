BANNED_PHRASES = [
    "fraud confirmed",
    "confirmed fraud",
    "is fraudulent",
    "final determination",
    "definitely fraud",
    "conclusively",
    "approve payment",
    "decline payment",
    "block payment",
    "close the case",
]


def check_banned_phrases(*texts: str) -> list[str]:
    combined = " ".join(t or "" for t in texts).lower()
    return [phrase for phrase in BANNED_PHRASES if phrase in combined]
