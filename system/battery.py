import psutil

def get_battery_status():
    """System battery percentage aur charging status check karta hai"""
    try:
        battery = psutil.sensors_battery()
        if battery is None:
            return "Maaf kijiyega boss, aapke system me battery status detect nahi ho raha hai."
            
        percent = battery.percent
        plugged = battery.power_plugged
        status = "charging par hai" if plugged else "charging par nahi hai"
        
        return f"boss, aapki battery abhi {percent} percent hai, aur laptop {status}."
    except Exception as e:
        print(f"[Battery Error] {e}")
        return "Maaf kijiyega, battery status check karne me koi dikkat aa rahi hai."