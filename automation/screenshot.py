import os
import datetime
import pyautogui

def take_screenshot():
    """
    Current screen ka screenshot leta hai aur use assets/ folder me 
    unique timestamp ke sath save karta hai.
    """
    try:
        # 1. Check karein ki 'assets' folder hai ya nahi, na ho to bana de
        folder_path = "assets"
        os.makedirs(folder_path, exist_ok=True)
        
        # 2. Ek unique filename generate karein date aur time ke sath
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        file_name = f"screenshot_{timestamp}.png"
        full_path = os.path.join(folder_path, file_name)
        
        # 3. Pyautogui se screen capture karke save karein
        pyautogui.screenshot(full_path)
        print(f"[Screenshot] Saved successfully at: {full_path}")
        
        return f"Ji boss, maine screenshot le liya hai, aur use assets folder me save kar diya hai."
    except Exception as e:
        print(f"[Screenshot Error] {e}")
        return "Maaf kijiyega boss, screenshot lene me koi dikkat aa rahi hai."