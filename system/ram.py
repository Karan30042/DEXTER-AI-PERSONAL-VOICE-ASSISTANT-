import psutil

def get_ram_status():
    """Current virtual memory (RAM) ka usage percentage fetch karta hai"""
    try:
        ram = psutil.virtual_memory()
        percent = ram.percent
        # Total RAM ko GB me dekhne ke liye use kiya ja sakta hai (optional)
        total_gb = round(ram.total / (1024 ** 3), 1)
        return f"boss, aapke system me abhi total {total_gb} GB me se {percent} percent RAM use ho rahi hai."
    except Exception as e:
        print(f"[RAM Error] {e}")
        return "RAM usage check karne me koi dikkat aa rahi hai."