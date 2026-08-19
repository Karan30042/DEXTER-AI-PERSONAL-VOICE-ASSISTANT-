# automation/bluetooth.py
import subprocess
import os

def toggle_bluetooth(state: str) -> str:
    """state can be 'on' or 'off'"""
    try:
        state_val = "On" if state.lower() == "on" else "Off"
        ps_script = f"""
        [void][Windows.Devices.Radios.Radio, Windows.System.Devices, ContentType=WindowsRuntime]
        $radios = [Windows.Devices.Radios.Radio]::GetRadiosAsync()
        while ($radios.Status -eq 'Started') {{ Start-Sleep -Milliseconds 50 }}
        $bluetooth = $radios.GetResults() | Where-Object {{ $_.Kind -eq 'Bluetooth' }}
        if ($bluetooth) {{
            $task = $bluetooth.SetStateAsync('{state_val}')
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
            return f"Ji boss, maine Bluetooth ko {state_val.lower()} kar diya hai."
        
        # Open Windows settings if execution fails or adapter isn't found
        os.system("start ms-settings:bluetooth")
        return "Boss, mujhe system me direct Bluetooth control nahi mila. Maine screen par settings panel open kar diya hai."
    except Exception as e:
        os.system("start ms-settings:bluetooth")
        return "Bluetooth toggle process execute nahi ho payi, par maine settings window open kar di hai."