from risk_intelligence_ai.shared.policies.no_determination import BANNED_PHRASES

CUSTOMER_COMMS_BANNED_PHRASES = [
    *BANNED_PHRASES,
    "risk score",
    "fraud score",
    "anomaly score",
    "rule hit",
    "shap",
    "threshold",
    "you committed fraud",
    "illegal activity",
    "model detected",
]


def check_customer_comms_banned_phrases(*texts: str) -> list[str]:
    combined = " ".join(text or "" for text in texts).lower()
    return [phrase for phrase in CUSTOMER_COMMS_BANNED_PHRASES if phrase in combined]
