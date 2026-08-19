# automation/media.py
import pyautogui

def play_pause_media() -> str:
    """Toggles play or pause state globally for active media (YouTube/Chrome/Spotify)."""
    try:
        # Simulates the hardware Play/Pause key found on multimedia keyboards
        pyautogui.press('playpause')
        return "Ji boss, media ko pause ya play kar diya hai."
    except Exception as e:
        print(f"[Media Error] Play/Pause failed: {e}")
        return "Media control karne me dikkat aayi, boss."

def next_track() -> str:
    """Skips to the next track on YouTube or any active player."""
    try:
        pyautogui.press('nexttrack')
        return "Ji boss, agla track play kar diya hai."
    except Exception as e:
        print(f"[Media Error] Next track failed: {e}")
        return "Agle track par skip nahi kar payi, boss."

def previous_track() -> str:
    """Goes back to the previous track."""
    try:
        pyautogui.press('prevtrack')
        return "Ji boss, pichla track play kar diya hai."
    except Exception as e:
        print(f"[Media Error] Previous track failed: {e}")
        return "Pichle track par back nahi kar payi, boss."