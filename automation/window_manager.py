# automation/window_manager.py
import pygetwindow as gw
import ctypes

def close_active_window() -> str:
    """Closes the currently active foreground window using native Windows API."""
    try:
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        if hwnd:
            ctypes.windll.user32.PostMessageW(hwnd, 0x0010, 0, 0) # Sends WM_CLOSE
            return "Ji boss, maine active window ko close kar diya hai."
        return "Boss, mujhe screen par koi active window nahi mili."
    except Exception as e:
        print(f"[Window Manager Error] Close active failed: {e}")
        return "Active window close karne me dikkat aayi, boss."

def close_specific_window(app_name: str) -> str:
    """Finds and closes a window containing the app_name string."""
    try:
        app_name_lower = app_name.lower().strip()
        if "chrome" in app_name_lower:
            app_name_lower = "google chrome"
        elif "editor" in app_name_lower or "code" in app_name_lower:
            app_name_lower = "visual studio code"

        windows = gw.getAllWindows()
        for w in windows:
            if app_name_lower in w.title.lower() and w.title != "":
                w.close() # Safely sends close event to that specific window
                return f"Ji boss, {app_name} ko close kar diya hai."
        return f"Boss, mujhe '{app_name}' naam ki koi open window nahi mili."
    except Exception as e:
        print(f"[Window Manager Error] Close specific failed: {e}")
        return f"Boss, {app_name} close karne me dikkat aayi."

def minimize_active_window() -> str:
    """Minimizes the currently active window using Win32 ShowWindow API."""
    try:
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 6) # SW_MINIMIZE code is 6
            return "Ji boss, active screen ko minimize kar diya hai."
        return "Mujhe minimize karne ke liye koi active screen nahi mili."
    except Exception as e:
        print(f"[Window Manager Error] Minimize active failed: {e}")
        return "Active window minimize nahi ho payi, boss."

def minimize_specific_window(app_name: str) -> str:
    """Finds and minimizes a window containing the app_name string."""
    try:
        app_name_lower = app_name.lower().strip()
        if "chrome" in app_name_lower:
            app_name_lower = "google chrome"
        elif "editor" in app_name_lower or "code" in app_name_lower:
            app_name_lower = "visual studio code"

        windows = gw.getAllWindows()
        for w in windows:
            if app_name_lower in w.title.lower() and w.title != "":
                if not w.isMinimized:
                    w.minimize()
                    return f"Ji boss, {app_name} ko minimize kar diya hai."
        return f"Boss, mujhe '{app_name}' naam ki koi open window nahi mili."
    except Exception as e:
        print(f"[Window Manager Error] Minimize target failed: {e}")
        return f"{app_name} ko minimize karne me dikkat aayi, boss."

def maximize_specific_window(app_name: str) -> str:
    """Finds, restores, and maximizes a target window by name."""
    try:
        app_name_lower = app_name.lower().strip()
        if "chrome" in app_name_lower:
            app_name_lower = "google chrome"
        elif "editor" in app_name_lower or "code" in app_name_lower:
            app_name_lower = "visual studio code"

        windows = gw.getAllWindows()
        for w in windows:
            if app_name_lower in w.title.lower() and w.title != "":
                if w.isMinimized:
                    w.restore()
                w.maximize()
                w.activate()
                return f"Ji boss, {app_name} ko screen par maximize kar diya hai."
        return f"Boss, mujhe background me '{app_name}' ka koi window nahi mila."
    except Exception as e:
        print(f"[Window Manager Error] Maximize target failed: {e}")
        return f"{app_name} ko maximize karne me dikkat aayi, boss."

def get_active_window_title() -> str:
    """Windows ctypes ka use karke active window ka title extract karta hai."""
    try:
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
        if length > 0:
            buf = ctypes.create_unicode_buffer(length + 1)
            ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
            return buf.value
        return ""
    except Exception as e:
        print(f"[Context Tracker] Error getting active window title: {e}")
        return ""

def get_active_app_context() -> dict:
    """Active window title ko parse karke system context aur recommendations return karta hai."""
    title = get_active_window_title()
    title_lower = title.lower()
    
    context = {
        "title": title,
        "app_type": "unknown",
        "friendly_name": "unknown application",
        "suggestion": "Main aapki is application me kya help karu, boss?"
    }
    
    # 1. VS Code detection
    if "visual studio code" in title_lower or ".py" in title_lower or "vscode" in title_lower:
        context["app_type"] = "vscode"
        context["friendly_name"] = "Visual Studio Code"
        context["suggestion"] = "Boss, kya is active file ke liye unit tests likhne hain, ya code me koi help chahiye?"
        
    # 2. Google Chrome detection
    elif "chrome" in title_lower or "google chrome" in title_lower:
        context["app_type"] = "chrome"
        context["friendly_name"] = "Google Chrome"
        context["suggestion"] = "Boss, kya main is active tab ka URL copy karu, ya page ka text read karu?"
        
    # 3. Notepad / Text Editors
    elif "notepad" in title_lower:
        context["app_type"] = "notepad"
        context["friendly_name"] = "Notepad"
        context["suggestion"] = "Boss, kya is note ko hamare long-term memory store me save karna hai?"
        
    # 4. Command Prompt / Terminal / PowerShell
    elif any(term in title_lower for term in ["cmd", "command prompt", "powershell", "terminal"]):
        context["app_type"] = "terminal"
        context["friendly_name"] = "Terminal Console"
        context["suggestion"] = "Boss, agar console me koi crash ya exception hai, toh main screen analyze karke fix kar sakti hoon."

    # 5. MS Office (Word / Excel / Teams)
    elif "word" in title_lower or "document" in title_lower:
        context["app_type"] = "word"
        context["friendly_name"] = "Microsoft Word Document"
        context["suggestion"] = "Boss, kya main is document se related koi reference online search karu?"

    return context