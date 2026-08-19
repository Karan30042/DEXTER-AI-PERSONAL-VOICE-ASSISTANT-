from voice.speech_to_text import stt
from backend.config import Config

WAKE_WORDS_LIST = [
    "victu", "victo", "victor", "vector", "vitu", "picto", 
    "bitu", "we too", "wit hu", "picture", "vito"
]

def check_wake_word(text: str) -> bool:
    """Check karta hai kya user ke bole gaye text me Victu ya usse milta-julta word hai"""
    text_lower = text.lower()
    return any(wake_word in text_lower for wake_word in WAKE_WORDS_LIST)