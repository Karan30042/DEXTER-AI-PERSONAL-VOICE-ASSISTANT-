from ctypes import cast, POINTER
import pythoncom
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

# Windows COM execution context
CLSCTX_ALL = 23

def get_volume_interface():
    """
    Self-Scanning interface: Ye function pycaw ke returned wrapper ko 
    dynamically scan karke raw Windows COM endpoint ko auto-detect karta hai.
    """
    try:
        pythoncom.CoInitialize()
        
        # 1. Speaker interface fetch karein
        devices = AudioUtilities.GetSpeakers()
        if not devices:
            print("[Volume] GetSpeakers returned None")
            return None
            
        raw_device = None
        
        # 2. AUTO-DETECT: Standard attribute names check karein
        for attr_name in ['device', '_device', 'com_device', 'IMMDevice', 'imm_device']:
            if hasattr(devices, attr_name):
                val = getattr(devices, attr_name)
                if hasattr(val, 'Activate'):
                    raw_device = val
                    break

        # 3. DYNAMIC SCANFALLBACK: Agar standard names na milein, to saare attributes scan karein
        if not raw_device:
            for attr_name in dir(devices):
                try:
                    val = getattr(devices, attr_name)
                    if val and hasattr(val, 'Activate'):
                        raw_device = val
                        break
                except Exception:
                    continue

        # 4. Direct check (agar wrapper na ho)
        if not raw_device and hasattr(devices, 'Activate'):
            raw_device = devices

        # 5. Agar raw COM pointer phir bhi na mile, to debug info print karein
        if not raw_device:
            print(f"[Volume Error] COM pointer not found. Available attributes: {dir(devices)}")
            return None

        # Activate aur Cast karein standard volume system me
        interface = raw_device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume = cast(interface, POINTER(IAudioEndpointVolume))
        return volume
        
    except Exception as e:
        print(f"[Volume Error] Connection failed: {e}")
        return None

def set_volume(level: int):
    """Volume ko 0 se 100 ke beech set karta hai"""
    try:
        volume = get_volume_interface()
        if volume:
            level = max(0, min(100, level))
            volume.SetMasterVolumeLevelScalar(level / 100.0, None)
            print(f"[Volume] Volume set to {level}%")
            return f"Ji boss, volume {level} percent kar diya hai."
        return "Maaf kijiyega boss, audio system me koi dikkat aa rahi hai."
    finally:
        try:
            pythoncom.CoUninitialize()
        except:
            pass

def change_volume(direction: str, step: int = 15):
    """Volume ko up ya down karta hai"""
    try:
        volume = get_volume_interface()
        if volume:
            current_volume = volume.GetMasterVolumeLevelScalar() * 100
            if direction == "up":
                new_volume = min(100, int(current_volume + step))
                volume.SetMasterVolumeLevelScalar(new_volume / 100.0, None)
                return f"Ji, volume badha diya hai."
            elif direction == "down":
                new_volume = max(0, int(current_volume - step))
                volume.SetMasterVolumeLevelScalar(new_volume / 100.0, None)
                return f"Ji, volume kam kar diya hai."
        return "Volume control kaam nahi kar raha."
    finally:
        try:
            pythoncom.CoUninitialize()
        except:
            pass