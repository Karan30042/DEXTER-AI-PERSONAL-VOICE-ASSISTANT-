import subprocess
import shutil

def open_vs_code():
    try:
        # System PATH check karke VS Code launch karna
        if shutil.which("code"):
            subprocess.Popen("code", shell=True)
            return "Opening Visual Studio Code"
        else:
            return "Visual Studio Code path not found in system environment."
    except Exception as e:
        return f"Error opening VS Code: {str(e)}"