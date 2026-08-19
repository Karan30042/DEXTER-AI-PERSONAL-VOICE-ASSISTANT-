# automation/wifi.py
import subprocess
import re
import os

def get_wifi_status() -> str:
    try:
        result = subprocess.run(
            ["netsh", "wlan", "show", "interfaces"], 
            capture_output=True, 
            text=True, 
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        output = result.stdout
        if "State" in output and "connected" in output:
            ssid_match = re.search(r"SSID\s+:\s+(.*)", output)
            if ssid_match:
                ssid = ssid_match.group(1).strip()
                return f"Ji boss, aapka system abhi '{ssid}' Wi-Fi network se connected hai."
        return "Boss, aapka system abhi kisi bhi Wi-Fi network se connected nahi hai."
    except Exception as e:
        print(f"[Wi-Fi Error] Status failed: {e}")
        return "Wi-Fi status detect karne me error aaya, boss."

def disconnect_wifi() -> str:
    try:
        subprocess.run(
            ["netsh", "wlan", "disconnect"], 
            capture_output=True, 
            text=True, 
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        return "Ji boss, maine Wi-Fi network ko disconnect kar diya hai."
    except Exception as e:
        print(f"[Wi-Fi Error] Disconnect failed: {e}")
        return "Wi-Fi disconnect karne me dikkat aayi, boss."

def toggle_wifi_radio(state: str) -> str:
    """Toggles Wi-Fi Radio state (On/Off) via WinRT API (Falls back to System Settings on failure)."""
    try:
        state_val = "On" if state.lower() == "on" else "Off"
        ps_script = f"""
        [void][Windows.Devices.Radios.Radio, Windows.System.Devices, ContentType=WindowsRuntime]
        $radios = [Windows.Devices.Radios.Radio]::GetRadiosAsync()
        while ($radios.Status -eq 'Started') {{ Start-Sleep -Milliseconds 50 }}
        $wifi = $radios.GetResults() | Where-Object {{ $_.Kind -eq 'WiFi' }}
        if ($wifi) {{
            $task = $wifi.SetStateAsync('{state_val}')
            while ($task.Status -eq 'Started') {{ Start-Sleep -Milliseconds 50 }}
            return "SUCCESS"
        }}
        return "NO_DEVICE"
        """
        result = subprocess.run(
            ["powershell", "-Command", ps_script],
            capture_output=True,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        output = result.stdout.strip()
        if "SUCCESS" in output:
            return f"Ji boss, maine Wi-Fi ko {state_val.lower()} kar diya hai."
        
        # Fallback helper if device is blocked or not found
        os.system("start ms-settings:network-wifi")
        return f"Boss, mujhe direct Wi-Fi adapter control nahi mila. Maine screen par Wi-Fi settings open kar di hain."
    except Exception as e:
        os.system("start ms-settings:network-wifi")
        return "Wi-Fi toggle system command fail ho gayi, par maine aapki settings open kar di hain."