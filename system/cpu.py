import psutil

def get_cpu_status():
    """CPU ka current usage percentage measure karta hai"""
    try:
        # Interval 0.5 seconds rakha hai taaki accurate current reading mile
        cpu_usage = psutil.cpu_percent(interval=0.5)
        return f"boss, abhi system ka CPU usage {cpu_usage} percent hai."
    except Exception as e:
        print(f"[CPU Error] {e}")
        return "CPU usage check karne me koi dikkat aa rahi hai."