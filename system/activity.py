# victu-ai/system/activity.py
import ctypes

class LastInputInfo(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_uint),
        ("dwTime", ctypes.c_uint)
    ]

def get_idle_duration() -> float:
    """Windows API ka use karke user ka idle time (in seconds) return karta hai."""
    lii = LastInputInfo()
    lii.cbSize = ctypes.sizeof(LastInputInfo)
    if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii)):
        millis = ctypes.windll.kernel32.GetTickCount() - lii.dwTime
        return millis / 1000.0
    return 0.0

class ActivityTracker:
    def __init__(self):
        self.active_seconds = 0
        self.break_threshold = 300  # 5 minutes (300s) idle rehne par timer reset ho jayega
        self.fatigue_threshold = 7200  # 2 hours (7200s) continuous active work target
        
    def update_and_check_fatigue(self, interval_seconds: int) -> bool:
        """
        User ki activity check karta hai. Agar user lagatar active hai toh time add karega.
        Agar threshold cross hota hai toh True return karega.
        """
        idle_time = get_idle_duration()
        
        if idle_time >= self.break_threshold:
            # Agar user ne 5 min se zyada break le liya hai, toh continuous session reset karein
            self.active_seconds = 0
            return False
        else:
            # User active hai, time increment karein
            self.active_seconds += interval_seconds
            if self.active_seconds >= self.fatigue_threshold:
                # Target meet hone par reset karein taaki loop doobara chal sake
                self.active_seconds = 0
                return True
                
        return False