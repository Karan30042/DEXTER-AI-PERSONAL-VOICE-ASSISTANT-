import subprocess
import os

def open_chrome() -> str:
    """
    Opens the Google Chrome browser on the user's computer.
    Call this function when the user asks to open Chrome, launch browser, or search something in Chrome.
    """
    try:
        # Windows command to open Chrome
        # Agar default path par install hai toh 'start chrome' directly kaam karta hai.
        subprocess.Popen(["start", "chrome"], shell=True)
        return "Google Chrome has been opened successfully."
    except Exception as e:
        return f"Failed to open Chrome. Error: {str(e)}"

