import screen_brightness_control as sbc

def set_brightness(level: int):
    """Brightness ko 0 se 100 ke beech set karta hai"""
    try:
        # Scale brightness between 0 and 100
        level = max(0, min(100, level))
        sbc.set_brightness(level)
        print(f"[Brightness] Brightness set to {level}%")
        return f"Ji boss, brightness {level} percent kar diya hai."
    except Exception as e:
        print(f"[Brightness] Error setting brightness: {e}")
        return "Maaf kijiyega boss, brightness control karne me koi dikkat aa rahi hai."

def change_brightness(direction: str, step: int = 20):
    """Brightness ko increase ya decrease karta hai"""
    try:
        current_brightness = sbc.get_brightness()[0]
        if direction == "up":
            new_brightness = min(100, current_brightness + step)
            sbc.set_brightness(new_brightness)
            return f"Ji, brightness badha di hai."
        elif direction == "down":
            new_brightness = max(0, current_brightness - step)
            sbc.set_brightness(new_brightness)
            return f"Ji, brightness kam kar di hai."
    except Exception as e:
        print(f"[Brightness] Error changing brightness: {e}")
        return "Brightness control kaam nahi kar raha."