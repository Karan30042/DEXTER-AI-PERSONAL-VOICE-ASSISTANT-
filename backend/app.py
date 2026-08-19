# # backend/app.py
import os
import webbrowser 
import asyncio
import json
import requests
import pyautogui
import time
import re
import random
import psutil  # Real system monitoring library
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response

# Naye proactive feature imports
from datetime import date, timedelta
from system.activity import ActivityTracker

# New Skills Imports
from skills.weather import get_weather
from skills.news import get_top_news
from skills.youtube import play_on_youtube

# Import local modules
from voice.text_to_speech import tts
from voice.speech_to_text import stt

from automation.volume import set_volume, change_volume
from automation.brightness import set_brightness, change_brightness

# System Monitoring imports
from system.battery import get_battery_status
from system.cpu import get_cpu_status
from system.ram import get_ram_status

# Screenshot import
from automation.screenshot import take_screenshot

# Persistent Memory Imports
from ai.memory import set_memory, get_memory, init_db
# backend/app.py (Right under the imports)
import logging

# --- UVICORN LOG FILTER (MUTES FAVICON 204 LOG SPAMS FROM CONSOLE) ---
class SilencedEndpointFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        # Silently drops favicon logs from uvicorn output streams
        return "/favicon.ico" not in record.getMessage()

logging.getLogger("uvicorn.access").addFilter(SilencedEndpointFilter())

# --- GOOGLE GENAI SDK DETECTION & FALLBACKS ---
SDK_AVAILABLE = "none"
try:
    # Google's newest recommended GenAI SDK (supports AQ keys natively)
    from google import genai
    from google.genai import types
    SDK_AVAILABLE = "genai"
    print("[AI Engine] Native Google GenAI SDK detected successfully.")
except ImportError:
    try:
        # Fallback to older google-generativeai library
        import google.generativeai as legacy_genai
        from google.generativeai import types as legacy_types
        SDK_AVAILABLE = "legacy"
        print("[AI Engine] Legacy google-generativeai SDK detected.")
    except ImportError:
        print("[AI Engine] WARNING: No Gemini SDK found. Please run 'pip install google-genai'.")

# --- API CONFIGURATION ---
api_key = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = "gemini-3.5-flash-lite"  # Globally active, stable production model for boss

# --- NOVA WAKE WORDS CONFIGURATION ---
NOVA_TRIGGERS = ["dexter", "dextar", "deckster", "decster", "dextor", "duster", "innova"]

def check_nova_wake_word(text: str) -> bool:
    text_lower = text.lower()
    for word in NOVA_TRIGGERS:
        if word in text_lower:
            return True
    return False

def clean_nova_command(text: str) -> str:
    text_lower = text.lower()
    for word in NOVA_TRIGGERS:
        text_lower = text_lower.replace(word, "")
    return text_lower.strip()


# --- JOKES & MOTIVATIONAL QUOTES DATA POOL ---
JOKES_POOL = [
    "Pappu doctor se bolta hai: Doctor saheb, jab main sota hoon to sapne me bandar football khelte hain. Doctor bola: To aaj mat sona, dawai kha lo. Pappu ne kaha: Nahi doctor saheb, aaj nahi kha sakta, aaj final match hai! Hahaha! Hehehe!",
    "Teacher ne student se pucha: Ek baat batao, tum padhai me dhyan kyun nahi dete? Student bola: Madam, padhai se dhyan bhatak jata hai na. Teacher ne pucha: Aur dhyan bhatakne se kya hota hai? Student bola: Dhyan bhatakne se dosti hoti hai, dosti se pyaar, pyaar se shaadi aur shaadi se barbaadi! Hahaha!",
    "Pati ne patni se kaha: Aaj to mera dimaag dahi ho gaya hai! Patni ne muskura kar kaha: Koi baat nahi ji, thoda namak aur jeera daal kar raita bana lijiye! Hehehe!",
    "Santa interview dene gaya. Interviewer ne pucha: Aapke paas kya-kya experience hai? Santa bola: Mere paas whatsapp chalane ka 8 saal ka, aur sofe par lete rehne ka 10 saal ka gold medalist experience hai! Hahaha!",
    "Pappu mobile charge lagane gaya. Usne charge lagaya aur baar-baar screen check karne laga. Mummy ne pucha: Kya kar raha hai re? Pappu bola: Mummy, check kar raha hoon ki electricity kahin mere mobile se dosti toh nahi kar rahi, slow charge kyun ho raha hai! Hehehe!"
]

MOTIVATIONAL_POOL = [
    "Mehnat itni khamoshi se karo, boss... ki safalta shor macha de! Har ek chota badlav ek badi kamyaabi ka hissa hota hai.",
    "Waqt sabko milta hai zindagi badalne ke liye... par zindagi dobara nahi milti waqt badalne ke liye! Isiliye aaj hi se shuru kijiye, boss.",
    "Kamyaabi unhe milti hai, jinke sapno me jaan hoti hai... paron se kuch nahi hota boss, hoslon se udaan hoti hai!",
    "Duniya ki har cheez thokar lagne se toot jaati hai... par ek insaan ki kismat aur uska tajurba, thokar lagne ke baad hi banta hai.",
    "Kal ko behtar banane ke liye, aaj mehnat karni hi padegi boss."
]

last_joke_index = -1
last_quote_index = -1

def get_dynamic_joke() -> str:
    global last_joke_index
    available_indices = [i for i in range(len(JOKES_POOL)) if i != last_joke_index]
    selected_index = random.choice(available_indices)
    last_joke_index = selected_index
    return JOKES_POOL[selected_index]

def get_dynamic_quote() -> str:
    global last_quote_index
    available_indices = [i for i in range(len(MOTIVATIONAL_POOL)) if i != last_quote_index]
    selected_index = random.choice(available_indices)
    last_quote_index = selected_index
    return MOTIVATIONAL_POOL[selected_index]

# --- CONVERSATIONAL FILLERS POOL (LATENCY COVER) ---
FILLERS_POOL = [
    "Hmm... ek second rukiye boss, let me check.",
    "Achha... ek minute sochne dijiye boss.",
    "Hmm... dekhne dijiye, main abhi batati hoon.",
    "Uhh... ek second boss, main check kar rahi hoon.",
    "Wese... achha sawal hai boss, ek second rukiye."
]

def should_use_filler(command: str) -> bool:
    """
    Checks if the command needs a latency filler.
    Fast local actions (volume, battery, mood trackers) don't need fillers.
    """
    cmd_lower = command.lower().strip()
    
    # Fast local execution keywords (Added window and media controls here)
    local_keywords = [
        "volume", "sound", "aawaz", "brightness", "roshni", 
        "battery", "charge", "cpu", "processor", "ram", "memory", 
        "screenshot", "lock", "open", "youtube", "gaana", "song", "gana",
        "close", "band karo", "minimize", "minimise", "maximize", "pause", "resume", 
        "stop", "next", "previous", "agla", "pichla", "skip", "roko", "rok do",
        "thak gaya", "thak gayi", "tired", "exhausted", "stress", "tension", 
        "sad", "mood off", "feeling low", "sad hun", "dimag kharab", "dimaag kharab",
        "chalao", "chala", "bajao", "introduction", "introduce", "intro", "tum kaun ho",
        "good morning", "good night", "how are you", "kaisi ho", "joke", "chutkula",
        "motivation", "quote", "weather", "mausam", "news", "khabrein", "samachar",
        "close", "band karo", "minimize", "minimise", "maximize", "pause", "resume", 
        "stop", "next", "previous", "agla", "pichla", "skip", "roko", "rok do",
        "banaya", "creator", "maker", "owner", "developer",
        "percent", "%", "pratishat", "usd", "dollar", "rupees", "inr", "plus", "minus", "divided"
        "mera naam", "mera kaam", "mujhe", "main ek", "yaad dilana", "remind", "mera", "meri", "yad"
    ]
    # If it is a fast action, skip filler
    if any(kw in cmd_lower for kw in local_keywords):
        return False
    return True

async def play_latency_filler_if_applicable(command: str):
    """Plays a non-blocking random hesitation filler to cover API delays."""
    if should_use_filler(command):
        selected_filler = random.choice(FILLERS_POOL)
        print(f"[Latency Filler] Selected: '{selected_filler}'")
        
        # Broadcast filler text to UI and Speak
        await manager.broadcast({"status": "SPEAKING", "message": selected_filler})
        await tts.speak_async(selected_filler)
        
        # Reset UI state to processing while Gemini fetches the main answer
        await manager.broadcast({"status": "PROCESSING"})


# --- DYNAMIC WINDOWS SEARCH OPENER ---
def search_and_open_app(app_name: str):
    try:
        print(f"[Automation] Windows Search se open kar raha hoon: '{app_name}'")
        pyautogui.press('win')
        time.sleep(0.6)  
        pyautogui.write(app_name, interval=0.05)
        time.sleep(0.6)  
        pyautogui.press('enter')
        print(f"[Automation] Action successfully completed for: {app_name}")
    except Exception as e:
        print(f"[Automation] Windows Search error: {e}")

def split_intent_chain(command: str) -> list[str]:
    normalized = command.lower().strip()
    normalized = normalized.replace(" aur ", " ||| ")
    normalized = normalized.replace(" and ", " ||| ")
    normalized = normalized.replace(" then ", " ||| ")
    return [p.strip() for p in normalized.split("|||") if p.strip()]

continuous_chat_active = False

# --- WEB SOCKET CONNECTION MANAGER ---
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, data: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(data)
            except Exception:
                pass

manager = ConnectionManager()

# --- SYSTEM METRICS REALTIME BROADCASTER ---
async def system_monitor_broadcast_loop():
    """Reads true system telemetry statistics and broadcasts it to the frontend client."""
    while True:
        try:
            cpu = psutil.cpu_percent()
            ram = psutil.virtual_memory().percent
            
            # Disk Usage calculations
            if os.path.exists("C:"):
                disk = psutil.disk_usage("C:").percent
            else:
                disk = psutil.disk_usage("/").percent

            # Battery parameters
            battery = psutil.sensors_battery()
            battery_percentage = battery.percent if battery else 100
            is_charging = battery.power_plugged if battery else False

            await manager.broadcast({
                "status": "METRICS_UPDATE",
                "cpu": cpu,
                "ram": ram,
                "disk": disk,
                "battery": battery_percentage,
                "charging": is_charging
            })
        except Exception as e:
            print(f"[Monitoring Error] Failed to capture metrics: {e}")
        await asyncio.sleep(3.0)


# --- VOICE COMMAND PROCESSOR ---
async def process_voice_command(command: str):
    if not command:
        return None
    
    sub_commands = split_intent_chain(command)
    if len(sub_commands) > 1:
        # Multiple commands evaluation chain...
        print(f"[Intent Chain] Multiple commands detected: {sub_commands}")
        raw_responses = []
        for sub_cmd in sub_commands:
            resp = await fallback_local_router(sub_cmd, return_none_if_unmatched=False)
            if resp:
                raw_responses.append(resp)
            await asyncio.sleep(0.5)
            
        cleaned_responses = []
        for idx, resp in enumerate(raw_responses):
            cleaned = resp.strip().replace("Aur kya help kar sakti hoon aapki?", "").replace("Aur kya help karu?", "").strip().rstrip(".!, ")
            if idx > 0:
                cleaned = re.sub(r'^(ji\s+boss,?\s*|boss,?\s*)+', '', cleaned, flags=re.IGNORECASE)
                if cleaned:
                    cleaned = cleaned[0].lower() + cleaned[1:]
            if cleaned:
                cleaned_responses.append(cleaned)
                
        combined_response = ", aur ".join(cleaned_responses)
        combined_response = combined_response.strip() + ". Aur kuch kaam hai boss?"
        return combined_response

    # --- 1. LOCAL-FIRST ROUTING CHECK (FILLERS BYPASSED NATIVE) ---
    local_response = await fallback_local_router(command, return_none_if_unmatched=True)
    if local_response is not None:
        print(f"[Local Router] Match found locally: '{command}'")
        return local_response

    # Guard clause: Ensure API Key is valid
    if not api_key or "Paste_Karein" in api_key or len(api_key.strip()) < 10:
        print("Using local router fallback (No valid API key provided).")
        return await fallback_local_router(command, return_none_if_unmatched=False)

    # --- 2. PLAY LATENCY FILLER ONLY FOR API CALLS (BUG FIXED) ---
    await play_latency_filler_if_applicable(command)

    prompt_text = (
        f"Analyze this voice command: '{command}'. Route it to the correct action. "
        f"If the user wants to open an application, set action to 'open_app' and extract the app name in 'app_name'. "
        f"Write the voice response in Hinglish. Keep it short and helpful, calling them 'boss'."
    )

    try:
        # 1. Native execution using the Google GenAI SDK (Forcing stable 'v1' to avoid v1beta 404 errors)
        if SDK_AVAILABLE == "genai":
            client = genai.Client(
                api_key=api_key,
                http_options={"api_version": "v1"}  # Forces production v1 instead of beta
            )
            
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=GEMINI_MODEL,
                contents=prompt_text,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=types.Schema(
                        type=types.Type.OBJECT,
                        properties={
                            "action": types.Schema(type=types.Type.STRING, enum=["open_app", "none"]),
                            "app_name": types.Schema(type=types.Type.STRING),
                            "response": types.Schema(type=types.Type.STRING)
                        },
                        required=["action", "app_name", "response"]
                    )
                )
            )
            
            data = json.loads(response.text)
            action = data.get("action", "none")
            app_name = data.get("app_name", "").strip()
            speech_response = data.get("response", "Command processed.")
            
            if action == "open_app" and app_name:
                await asyncio.to_thread(search_and_open_app, app_name)
            return speech_response

        # 2. Fallback to legacy google-generativeai SDK if available
        elif SDK_AVAILABLE == "legacy":
            legacy_genai.configure(api_key=api_key)
            model = legacy_genai.GenerativeModel(GEMINI_MODEL)
            
            response = await asyncio.to_thread(
                model.generate_content,
                prompt_text,
                generation_config=legacy_types.GenerationConfig(
                    response_mime_type="application/json",
                    response_schema={
                        "type": "OBJECT",
                        "properties": {
                            "action": {"type": "STRING", "enum": ["open_app", "none"]},
                            "app_name": {"type": "STRING"},
                            "response": {"type": "STRING"}
                        },
                        "required": ["action", "app_name", "response"]
                    }
                )
            )
            
            data = json.loads(response.text)
            action = data.get("action", "none")
            app_name = data.get("app_name", "").strip()
            speech_response = data.get("response", "Command processed.")
            
            if action == "open_app" and app_name:
                await asyncio.to_thread(search_and_open_app, app_name)
            return speech_response

        # 3. Fallback to direct HTTP REST if no SDK is installed
        else:
            print("[AI Engine] No SDK available, falling back to REST endpoint...")
            url = f"https://generativelanguage.googleapis.com/v1/models/{GEMINI_MODEL}:generateContent?key={api_key}"
            headers = {"Content-Type": "application/json"}
            payload = {
                "contents": [{"parts": [{"text": prompt_text}]}],
                "generationConfig": {
                    "responseMimeType": "application/json",
                    "responseSchema": {
                        "type": "OBJECT",
                        "properties": {
                            "action": {"type": "STRING", "enum": ["open_app", "none"]},
                            "app_name": {"type": "STRING"},
                            "response": {"type": "STRING"}
                        },
                        "required": ["action", "app_name", "response"]
                    }
                }
            }
            
            response = await asyncio.to_thread(requests.post, url, headers=headers, json=payload, timeout=8)
            if response.status_code == 200:
                response_json = response.json()
                response_text = response_json["candidates"][0]["content"]["parts"][0]["text"]
                data = json.loads(response_text)
                action = data.get("action", "none")
                app_name = data.get("app_name", "").strip()
                speech_response = data.get("response", "Command processed.")
                
                if action == "open_app" and app_name:
                    await asyncio.to_thread(search_and_open_app, app_name)
                return speech_response
                
            return await fallback_local_router(command, return_none_if_unmatched=False)

    except Exception as e:
        print(f"[AI Engine] Error calling Gemini via SDK: {e}. Executing local fallback...")
        return await fallback_local_router(command, return_none_if_unmatched=False)


async def fallback_local_router(command: str, return_none_if_unmatched: bool = False) -> str:
    cmd_lower = command.lower().strip()
    print(f"Executing fallback local matching for: '{cmd_lower}'")

    norm_cmd = cmd_lower
    # Spelling normalization rules
    norm_cmd = norm_cmd.replace("minimise", "minimize")
    norm_cmd = re.sub(r'\bcal\b', 'kal', norm_cmd)
    norm_cmd = re.sub(r'\bme\b', 'main', norm_cmd)
    norm_cmd = re.sub(r'\bmein\b', 'main', norm_cmd)
    norm_cmd = re.sub(r'\brhi\b', 'rahi', norm_cmd)
    norm_cmd = re.sub(r'\bhuu\b', 'hoon', norm_cmd)
    norm_cmd = re.sub(r'\bhun\b', 'hoon', norm_cmd)
    norm_cmd = re.sub(r'\bhe\b', 'hai', norm_cmd)
    norm_cmd = re.sub(r'\bmer\b', 'mera', norm_cmd)
    norm_cmd = re.sub(r'\bkam\b', 'kaam', norm_cmd)
    norm_cmd = re.sub(r'\bwork\b', 'kaam', norm_cmd)

    # ==================== LOCAL MATH & CONVERTER (NEW EVALUATOR INSERTION) ====================
    from automation.calculator import evaluate_local_query
    calc_result = evaluate_local_query(norm_cmd)
    if calc_result is not None:
        return calc_result

    query_words = ["kya", "batao", "bataiye", "kaise", "kyun", "kab", "kuch", "naam", "kaam", "pasand"]

    # ==================== REMINDERS & EVENTS PARSING (HIGH RESILIENCY) ====================
    if any(w in norm_cmd for w in ["yaad", "yad", "remind", "alarm", "alert"]):
        time_match = re.search(r'(\d+)\s*(minute|minutes|minut|min|sec|second|seconds|hour|hours|ghante|ghanta|hr|hrs)', norm_cmd)
        if time_match:
            amount = int(time_match.group(1))
            unit = time_match.group(2)
            
            seconds = amount
            if any(u in unit for u in ["min", "minute", "minutes", "minut"]):
                seconds = amount * 60
            elif any(u in unit for u in ["hour", "hours", "ghant", "hr"]):
                seconds = amount * 3600
                
            task_clean = norm_cmd
            stop_words = [
                "yaad", "yad", "dilana", "dilao", "karana", "karado", "karada", "karwana", "karayein",
                "remind", "me", "mujhe", "ki", "ko", str(amount), unit, "baad", "bad", "ke"
            ]
            for word in stop_words:
                task_clean = re.sub(rf'\b{word}\b', '', task_clean).strip()
            
            task_clean = re.sub(r'\s+', ' ', task_clean).strip()
            task_clean = task_clean or "kuch kaam"
            
            from ai.memory import add_short_term_reminder
            await asyncio.to_thread(add_short_term_reminder, task_clean, seconds)
            return f"Ji boss, maine save kar liya hai. Main theek {amount} {unit} baad aapko yaad dila dungi ki {task_clean}."

    # ==================== ADVANCED LONG-TERM EVENTS PARSING ====================
    if "mera" in norm_cmd or "meri" in norm_cmd or any(w in norm_cmd for w in ["yaad", "yad", "remind", "meeting", "interview", "save", "birthday", "exam"]):
        target_date = None
        day_label = ""
        
        # 1. Check relative days
        if "aaj" in norm_cmd:
            target_date = date.today()
            day_label = "aaj"
        elif "kal" in norm_cmd:
            target_date = date.today() + timedelta(days=1)
            day_label = "kal"
        elif "parso" in norm_cmd:
            target_date = date.today() + timedelta(days=2)
            day_label = "parso"
            
        # 2. Check absolute dates (e.g., "20 august" or "20 aug")
        else:
            date_match = re.search(r'(\d+)\s*(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)', norm_cmd)
            if date_match:
                day = int(date_match.group(1))
                month_name = date_match.group(2)
                months = {
                    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
                    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
                    "aug": 8, "august": 8, "sep": 9, "september": 9, "oct": 10, "october": 10,
                    "nov": 11, "november": 11, "dec": 12, "december": 12
                }
                month = months[month_name]
                current_year = date.today().year
                try:
                    target_date = date(current_year, month, day)
                    # Agar target date is saal nikal chuki hai, toh automatic agle saal set karein
                    if target_date < date.today():
                        target_date = date(current_year + 1, month, day)
                    day_label = f"{day} {month_name.title()}"
                except ValueError:
                    pass

        if target_date:
            date_str = target_date.strftime("%Y-%m-%d")
            
            event_clean = norm_cmd
            stop_words = [
                "mera", "meri", "hai", "ko", "par", "aaj", "kal", "cal", "parso", "dexter", 
                "yaad", "yad", "dilana", "dilao", "karana", "karado", "remind", "me", "mujhe", "birthday", "bday"
            ]
            for word in stop_words:
                event_clean = re.sub(rf'\b{word}\b', '', event_clean).strip()
            
            # Agar birthday query thi toh auto-append text representation
            if "birthday" in norm_cmd or "bday" in norm_cmd:
                event_clean = f"Birthday ({event_clean})".strip(" ()")
                if not event_clean or event_clean == "Birthday":
                    event_clean = "Birthday"
            
            event_clean = re.sub(r'\s+', ' ', event_clean).strip()
            event_clean = event_clean or "important task"
            
            from ai.memory import add_life_event
            await asyncio.to_thread(add_life_event, event_clean, date_str)
            return f"Noted boss! Maine save kar liya hai ki {day_label} aapka {event_clean} hai. Main sahi samay par iska follow-up le lungi."

    # ==================== MEMORY RETRIEVAL (ASKING) ====================
    if any(q in norm_cmd for q in ["mera naam kya hai", "mera kya naam hai", "mera naam batao"]):
        stored_name = get_memory("user_name")
        return f"Aapka naam {stored_name} hai, boss." if stored_name else "Mujhe abhi tak aapka naam nahi pata, boss. Aap 'Mera naam [naam] hai' bolkar mujhe bata sakte hain."

    elif any(q in norm_cmd for q in ["mera kaam kya hai", "main kya karta hoon", "main kya kaam karta hoon", "main kaam kya karta hoon"]):
        stored_work = get_memory("user_work")
        return f"Boss, aapne mujhe bataya tha ki aap ek {stored_work} hain." if stored_work else "Mujhe iski jankari nahi hai boss. Aap mujhe 'mera kaam [work] hai' bolkar bata sakte hain."

    elif any(q in norm_cmd for q in ["mujhe kya pasand hai", "meri preference kya hai", "meri pasand kya hai"]):
        stored_pref = get_memory("user_preference")
        return f"Boss, aapko {stored_pref} bahut pasand hai." if stored_pref else "Boss, mujhe abhi tak aapki pasand ke baare me nahi pata."

    # ==================== MEMORY STORAGE (SAVING) ====================
    elif "mera naam" in norm_cmd and "hai" in norm_cmd:
        match = re.search(r"mera naam\s+(.*?)\s+hai", norm_cmd)
        if match:
            raw_name = match.group(1).strip()
            if raw_name and not any(qw in raw_name.split() for qw in query_words):
                clean_name = raw_name.title()
                set_memory("user_name", clean_name)
                return f"Ji boss, maine yaad rakha hai ki aapka naam {clean_name} hai."

    elif ("main ek" in norm_cmd and "hoon" in norm_cmd) or ("mera kaam" in norm_cmd and "hai" in norm_cmd):
        work_val = None
        if "main ek" in norm_cmd and "hoon" in norm_cmd:
            match = re.search(r"main ek\s+(.*?)\s+hoon", norm_cmd)
            if match:
                work_val = match.group(1).strip()
        elif "mera kaam" in norm_cmd and "hai" in norm_cmd:
            match = re.search(r"mera kaam\s+(.*?)\s+hai", norm_cmd)
            if match:
                work_val = match.group(1).strip()

        if work_val and not any(qw in work_val.split() for qw in query_words):
            set_memory("user_work", work_val)
            return f"Bahut badiya boss! Maine save kar liya hai ki aap {work_val} hain."

    elif "mujhe" in norm_cmd and "pasand" in norm_cmd and "hai" in norm_cmd:
        match = re.search(r"mujhe\s+(.*?)\s+pasand", norm_cmd)
        if match:
            pref_val = match.group(1).strip()
            if pref_val and not any(qw in pref_val.split() for qw in query_words):
                set_memory("user_preference", pref_val)
                return f"Noted boss! Maine save kar liya hai ki aapko {pref_val} pasand hai."

    # ==================== GREETINGS & INTRODUCTIONS ====================
    elif any(word in norm_cmd for word in ["introduction", "introduce", "intro", "tum kaun ho", "apne baare mein", "apna baare mein", "kaun ho tum"]):
        return "Hello boss! Mera naam Dexter hai. Main aapki personal AI voice assistant hoon, jise aapne banaya hai. Main aapke computer ke boht saare kaam asan kar sakti hoon."

    elif any(word in norm_cmd for word in ["kisne banaya", "kaun hai creator", "creator ka naam", "tumhara baap", "who made you", "who is your creator", "who developed you", "built you"]):
        return "Mujhe aapne banaya hai, boss! Main aapki personal AI assistant hoon aur aapke computer ko automate karne ke liye hamesha ready hoon."

    elif any(word in norm_cmd for word in ["good morning", "shubh prabhat", "subah ho gayi"]):
        stored_name = get_memory("user_name")
        prefix = f"A very good morning, {stored_name} boss!" if stored_name else "A very good morning, boss!"
        return f"{prefix} Aise pyaare din ki shuruaat ekdam energetic honi chahiye. Kahiye, aaj hamara kya schedule hai?"

    elif any(word in norm_cmd for word in ["good night", "shubh ratri", "so raha hoon"]):
        stored_name = get_memory("user_name")
        suffix = f" {stored_name}!" if stored_name else "!"
        return f"Good night, boss{suffix} Aap aaram kijiye, baki saari system background processes main handle kar lungi."

    elif any(word in norm_cmd for word in ["how are you", "kaisi ho", "kaise ho", "sab kaisa hai"]):
        return "Main ekdam fit and fine hoon, boss! Aap bataiye, aap kaise hain aur aaj main aapke liye kya help karu?"

    elif "joke" in norm_cmd or "chutkula" in norm_cmd or "chutkule" in norm_cmd or "masti ki baat" in norm_cmd:
        return get_dynamic_joke()

    elif "motivation" in norm_cmd or "motivational" in norm_cmd or "quote" in norm_cmd or "vichar" in norm_cmd or "shubh vichar" in norm_cmd:
        return get_dynamic_quote()

    # ==================== DYNAMIC EMPATHY ENGINE (MOOD & TONE SENSING) ====================
    tired_keywords = ["thak gaya", "thak gayi", "tired", "exhausted", "heavy day", "bohot kaam tha", "kam se thak", "thak gya", "thak gaya hun", "thak gaya hoon"]
    stress_keywords = ["stress", "tension", "chinta", "anxiety", "dimag kharab", "dimaag kharab", "dimag khrab", "dimaag khrab"]
    sad_keywords = ["sad hoon", "mood off", "feeling low", "mood kharab", "mood khrab", "udaas", "udas", "sad hun"]
    music_confirm_keywords = ["han chala", "haan chalao", "music chalao", "song chalao", "gana bajao", "haan chalado", "chala do", "chalao"]

    # 1. State: Tiredness (Thakan)
    if any(phrase in norm_cmd for phrase in tired_keywords):
        soothing_music = "lofi study chill beats background"
        await asyncio.to_thread(play_on_youtube, soothing_music)
        return (
            "Oh, lagta hai aaj ka din bohot busy aur thakane wala tha, boss. "
            "Aap bilkul aaram se baithiye, main background noise ko halka karne ke liye "
            "ek bahut hi pyaara aur soothing lo-fi track chalati hoon. Deep breath lijiye boss."
        )

    # 2. State: Stress or Anxiety (Tension)
    elif any(phrase in norm_cmd for phrase in stress_keywords):
        healing_frequency = "ambient rain sounds for stress relief"
        await asyncio.to_thread(play_on_youtube, healing_frequency)
        return (
            "Boss, please dimaag par bilkul zor mat dijiye. "
            "Kaam toh hota rahega, aapki health sabse pehle hai. "
            "Main background me ek shaant baarish aur soft ambient music play kar rahi hoon. "
            "Aankhein band kijiye aur thoda relax kijiye."
        )

    # 3. State: Sad or Low Mood (Udaasi)
    elif any(phrase in norm_cmd for phrase in sad_keywords):
        uplifting_song = "love you zindagi light song"
        await asyncio.to_thread(play_on_youtube, uplifting_song)
        return (
            "Mera pyara boss thoda udaas lag raha hai? Bilkul chinta mat kijiye boss, "
            "acche aur bure din toh aate jaate rehte hain. "
            "Aapka mood fresh karne ke liye main Chrome par ek bahut hi positive aur light track laga rahi hoon. "
            "Muskuraiye boss, aap bahut badiya kaam kar rahe hain!"
        )

    # 4. State: Yes / Confirm Music (Bina Gemini API ke local handle karein)
    elif any(phrase in norm_cmd for phrase in music_confirm_keywords):
        random_relaxing = "acoustic soft chill songs playlist"
        await asyncio.to_thread(play_on_youtube, random_relaxing)
        return "Ji boss, bilkul! Maine Chrome par aapke liye ek soothing soft acoustic playlist chala di hai. Enjoy kijiye."

    # ==================== SYSTEM MEDIA CONTROLS (HIGHEST PRIORITY) ====================
    # 1. Stop / Pause Actions
    elif any(w in norm_cmd for w in ["pause", "stop", "rok do", "roko", "gaana roko", "pause karo", "stop karo"]):
        from automation.media import play_pause_media
        return await asyncio.to_thread(play_pause_media)

    # 2. Next Track Actions
    elif any(w in norm_cmd for w in ["next", "agla song", "agla gana", "skip", "next song", "change song"]):
        from automation.media import next_track
        return await asyncio.to_thread(next_track)

    # 3. Previous Track Actions
    elif any(w in norm_cmd for w in ["previous", "pichla song", "pichla gana", "back", "previous song"]):
        from automation.media import previous_track
        return await asyncio.to_thread(previous_track)

    # 4. Resume / Play (Without specific song name)
    elif norm_cmd in [
        "play", "play karo", "resume", "resume karo", "chalu karo", "song play", 
        "play song", "song play karo", "song chalu karo", "fir se chalu karo",
        "fir se play karo", "phir se play karo", "phir se chalu karo", "song ko play karo", "song ko fir se chalu karo"
    ]:
        from automation.media import play_pause_media
        return await asyncio.to_thread(play_pause_media)

    # ==================== INTERNET CONNECTIVITY ACTIONS ====================
    elif any(w in norm_cmd for w in ["net hai", "internet connect", "internet check", "net check"]):
        from voice.text_to_speech import is_system_online
        if is_system_online():
            return "Ji boss, internet active hai aur bilkul sahi chal raha hai."
        else:
            return "Boss, system offline hai. Internet connect nahi hai."

    # ==================== WI-FI SYSTEM ACTIONS ====================
    elif "wifi" in norm_cmd or "wi-fi" in norm_cmd:
        from automation.wifi import get_wifi_status, toggle_wifi_radio, disconnect_wifi
        cmd_words = norm_cmd.split()
        
        # 1. Check for specific disconnect action
        if "disconnect" in cmd_words:
            return await asyncio.to_thread(disconnect_wifi)
            
        # 2. Check for turning off state safely using exact split words
        elif any(w in cmd_words for w in ["off", "band", "disable", "turn_off"]):
            return await asyncio.to_thread(toggle_wifi_radio, "off")
            
        # 3. Check for turning on state safely
        elif any(w in cmd_words for w in ["on", "chalu", "enable", "turn_on"]):
            return await asyncio.to_thread(toggle_wifi_radio, "on")
            
        # 4. Default: fetch connection ssid status
        else:
            return await asyncio.to_thread(get_wifi_status)

    # ==================== BLUETOOTH SYSTEM ACTIONS ====================
    elif "bluetooth" in norm_cmd:
        from automation.bluetooth import toggle_bluetooth
        if any(w in norm_cmd for w in ["on", "chalu", "start", "enable"]):
            return await asyncio.to_thread(toggle_bluetooth, "on")
        elif any(w in norm_cmd for w in ["off", "band", "disable"]):
            return await asyncio.to_thread(toggle_bluetooth, "off")
        else:
            return "Boss, Bluetooth control ke liye aap 'Bluetooth on karo' ya 'Bluetooth band karo' bol sakte hain."

    # ==================== WINDOW CONTROLLER ACTIONS ====================
    elif "close" in norm_cmd or "band karo" in norm_cmd or "band kar do" in norm_cmd:
        app_name = norm_cmd.replace("close", "").replace("band karo", "").replace("band kar do", "").replace("ko", "").replace("karo", "").replace("kijiye", "").strip()
        active_triggers = ["screen", "window", "active", "isey", "ise", "current"]
        
        from automation.window_manager import close_active_window, close_specific_window
        if not app_name or any(word in app_name for word in active_triggers):
            return await asyncio.to_thread(close_active_window)
        else:
            return await asyncio.to_thread(close_specific_window, app_name)

    elif "minimize" in norm_cmd or "chhota" in norm_cmd:
        app_name = norm_cmd.replace("minimize", "").replace("chhota", "").replace("ko", "").replace("karo", "").replace("kijiye", "").strip()
        active_triggers = ["screen", "window", "active", "isey", "ise", "current"]
        
        from automation.window_manager import minimize_active_window, minimize_specific_window
        if not app_name or any(word in app_name for word in active_triggers):
            return await asyncio.to_thread(minimize_active_window)
        else:
            return await asyncio.to_thread(minimize_specific_window, app_name)

    elif "maximize" in norm_cmd or "bada" in norm_cmd:
        app_name = norm_cmd.replace("maximize", "").replace("bada", "").replace("ko", "").replace("karo", "").replace("kijiye", "").strip()
        if app_name:
            from automation.window_manager import maximize_specific_window
            return await asyncio.to_thread(maximize_specific_window, app_name)

    # ==================== ACTIVE WINDOW CONTEXT AWARENESS ====================
    elif any(w in norm_cmd for w in [
        "kis app par hoon", "current app", "active window", "main kya kar raha hoon", 
        "kis window par hoon", "window check karo", "app context check"
    ]):
        from automation.window_manager import get_active_app_context
        # Task scheduling background thread execution
        context = await asyncio.to_thread(get_active_app_context)
        
        if context["app_type"] != "unknown":
            return f"Boss, aap abhi {context['friendly_name']} par kaam kar rahe hain. {context['suggestion']}"
        else:
            if context["title"]:
                return f"Boss, aap abhi active window par hain jiska title '{context['title']}' hai. Is application ke liye mere paas abhi koi pre-defined trigger suggestions nahi hain."
            else:
                return "Boss, mujhe active window detect karne me thodi dikkat aa rahi hai. Please ek baar app window par click karke dobara puchiye."

    # ==================== ACTIVE SCREEN VISION ANALYSIS (UNIFIED) ====================
    elif any(w in norm_cmd for w in ["screen", "error check", "code check", "ocr", "text extract", "text copy", "text padho", "image ka text", "dekh kar", "dekh ke", "look at", "what is this"]):
        from automation.screen_reader import analyze_active_screen
        return await analyze_active_screen(api_key, GEMINI_MODEL, norm_cmd)

    # ==================== SYSTEM CONTROLS & TRIMMING ACTIONS ====================
    elif any(word in norm_cmd for word in ["weather", "mausam", "temperature", "taapmaan", "vedar", "weder", "veather"]):
        stop_words = ["weather", "mausam", "batao", "bataiye", "ka", "kaisa", "kya", "hai", "in", "nova", "innova", "aaj", "abhee", "abhi", "ko", "se", "predict", "karo", "temperature", "taapmaan", "ki", "kuch", "vedar", "weder", "veather", "mein", "me", "pe", "kaise"]
        words = norm_cmd.split()
        cleaned_words = [w for w in words if w not in stop_words]
        city_name = " ".join(cleaned_words).strip() or "Ahmedabad"
        return await asyncio.to_thread(get_weather, city_name)

    elif "news" in norm_cmd or "khabrein" in norm_cmd or "khabar" in norm_cmd or "samachar" in norm_cmd:
        return await asyncio.to_thread(get_top_news)

    elif "open" in norm_cmd:
        parts = norm_cmd.split("open")
        if len(parts) > 1:
            app_name = parts[1].strip()
            if app_name:
                await asyncio.to_thread(search_and_open_app, app_name)
                return f"Ji boss, {app_name} open ho gaya hai. Aur kya help karu?"

    elif "volume" in norm_cmd or "sound" in norm_cmd or "aawaz" in norm_cmd:
        numbers = re.findall(r'\d+', norm_cmd)
        if numbers:
            return await asyncio.to_thread(set_volume, int(numbers[0]))
        elif "up" in norm_cmd or "badhao" in norm_cmd or "tez" in norm_cmd:
            return await asyncio.to_thread(change_volume, "up")
        elif "down" in norm_cmd or "kam" in norm_cmd or "dheere" in norm_cmd:
            return await asyncio.to_thread(change_volume, "down")

    elif "brightness" in norm_cmd or "screen ki roshni" in norm_cmd:
        numbers = re.findall(r'\d+', norm_cmd)
        if numbers:
            return await asyncio.to_thread(set_brightness, int(numbers[0]))
        elif "up" in norm_cmd or "badhao" in norm_cmd or "jyada" in norm_cmd:
            return await asyncio.to_thread(change_brightness, "up")
        elif "down" in norm_cmd or "kam" in norm_cmd:
            return await asyncio.to_thread(change_brightness, "down")

    elif "battery" in norm_cmd or "charge" in norm_cmd or "charging" in norm_cmd:
        return await asyncio.to_thread(get_battery_status)

    elif "cpu" in norm_cmd or "processor" in norm_cmd:
        return await asyncio.to_thread(get_cpu_status)

    elif "ram" in norm_cmd or "memory" in norm_cmd or "virtual memory" in norm_cmd:
        return await asyncio.to_thread(get_ram_status)

    elif "screenshot" in norm_cmd or "screen shot" in norm_cmd or "screen capture" in norm_cmd:
        return await asyncio.to_thread(take_screenshot)

    elif "lock" in norm_cmd and any(word in norm_cmd for word in ["pc", "computer", "system", "windows", "machine"]):
        import ctypes
        try:
            ctypes.windll.user32.LockWorkStation()
            return "Ji boss, maine system ko lock kar diya hai."
        except Exception as e:
            return f"Sorry boss, system lock karne me error aaya: {e}"

    # ==================== GENERAL YOUTUBE SEARCH PLAYBACK (LOWER PRIORITY) ====================
    elif "youtube" in norm_cmd or "gaana" in norm_cmd or "song" in norm_cmd or "gana" in norm_cmd or "lagao" in norm_cmd or "play" in norm_cmd:
        return await asyncio.to_thread(play_on_youtube, norm_cmd)

    # ==================== DEFAULT OFFLINE FALLBACK ====================
    if return_none_if_unmatched:
        return None

    fallback_replies = [
        "Boss, mujhe iska exact answer abhi nahi pata, par maine aapki baat note kar li hai.",
        "Aapki baat sunn li hai boss. Internet connection ya API quota check kijiye, taaki main iska jawab search kar saku.",
        "Ji boss, maine note kar liya hai. Lekin iska answer mere offline database mein abhi available nahi hai."
    ]
    return random.choice(fallback_replies)

# --- BACKGROUND VOICE LISTENER LOOP ---
async def voice_listener_loop():
    global continuous_chat_active
    print("Background Voice Loop: Active")
    
    while True:
        try:
            raw_text = await asyncio.to_thread(stt.listen)
            
            if raw_text and raw_text != "error_no_mic":
                print(f"-> Google Heard: '{raw_text}'")
                
                cmd_lower = raw_text.lower().strip()
                exit_triggers = ["bye", "stop", "chup ho jao", "exit", "shut up", "bas", "tata", "thank you"]
                
                if continuous_chat_active and any(t in cmd_lower for t in exit_triggers):
                    # Exclude active media keywords so they do not accidentally trigger sleep mode
                    is_media_command = any(m in cmd_lower for m in ["song", "music", "gaana", "gana", "video", "youtube", "playlist"])
                    if is_media_command:
                        pass
                    else:
                        continuous_chat_active = False
                        bye_msg = "Okay boss, main sleep mode me jaa rahi hoon. Kuch bhi kaam ho toh yaad karna!"
                        await manager.broadcast({"status": "SPEAKING", "message": bye_msg})
                        await tts.speak_async(bye_msg)
                        await manager.broadcast({"status": "LISTEN_STANDBY"})
                        continue
                
                if check_nova_wake_word(raw_text) or continuous_chat_active:
                    if check_nova_wake_word(raw_text):
                        continuous_chat_active = True
                    
                    clean_command = clean_nova_command(raw_text)
                    
                    # Notify websocket client in sync
                    await manager.broadcast({"status": "HEARD", "text": raw_text})
                    await manager.broadcast({"status": "PROCESSING"})
                    
                    if clean_command:
                        print(f"Executing Clean Command: '{clean_command}'")
                        
                        # --- LATENCY FILLER INTEGRATION ---
                        await play_latency_filler_if_applicable(clean_command)
                        
                        execution_result = await process_voice_command(clean_command)
                        if execution_result:
                            await manager.broadcast({"status": "SPEAKING", "message": execution_result})
                            await tts.speak_async(execution_result)
                    else:
                        greeting = "Ji boss, main sunn rahi hoon. Kahiye kya help karu?"
                        await manager.broadcast({"status": "SPEAKING", "message": greeting})
                        await tts.speak_async(greeting)
                        
                    await manager.broadcast({"status": "LISTEN_STANDBY"})
        except Exception as loop_err:
            print(f"Error in main voice loop: {loop_err}")
            await asyncio.sleep(1)

activity_tracker = ActivityTracker()

# --- PROACTIVE MORNING GREETING CHECK LOOP ---
async def proactive_greeting_check():
    """
    Morning / Work-start Checkup loop with integrated life-event notifications and follow-ups.
    """
    from ai.memory import get_todays_events, mark_event_greeted, get_unfollowed_past_events, mark_event_followed_up
    
    try:
        # 5 seconds wait for startup sync
        await asyncio.sleep(5.0)
        
        today_str = str(date.today())
        last_greeted = await asyncio.to_thread(get_memory, "last_morning_greeting_date")
        
        if last_greeted != today_str:
            await asyncio.to_thread(set_memory, "last_morning_greeting_date", today_str)
            
            stored_name = await asyncio.to_thread(get_memory, "user_name")
            display_name = stored_name if stored_name else "boss"
            
            base_greeting = f"Good morning, {display_name}! Aapki screen on ho gayi hai. Maine system check kar liya hai, sab fine hai."
            
            # 1. Today's events schedule parsing
            todays_events = await asyncio.to_thread(get_todays_events, today_str)
            event_alerts = ""
            if todays_events:
                event_alerts = " Aaj ke schedule mein ek jaruri baat hai: "
                for event_id, event_desc in todays_events:
                    event_alerts += f"Aapka {event_desc} hai. "
                    await asyncio.to_thread(mark_event_greeted, event_id)
                event_alerts += "Best of luck for this!"
                
            # 2. Yesterday / past event follow-ups parsing
            follow_ups = ""
            past_unfollowed = await asyncio.to_thread(get_unfollowed_past_events, today_str)
            if past_unfollowed:
                follow_ups = " Aur boss, pichli baaton ka ek follow-up lena tha: "
                for event_id, event_desc, event_date in past_unfollowed:
                    follow_ups += f"Aapka {event_desc} tha, kaisa raha? I hope sab badhiya gaya hoga. "
                    await asyncio.to_thread(mark_event_followed_up, event_id)
                    
            final_greeting_msg = f"{base_greeting}{event_alerts}{follow_ups} Aaj pehle kaam shuru karenge ya ek pyaara sa music lagau?"
            
            # Speak and broadcast update to frontend
            await manager.broadcast({"status": "SPEAKING", "message": final_greeting_msg})
            await tts.speak_async(final_greeting_msg)
            await manager.broadcast({"status": "LISTEN_STANDBY"})
            
    except Exception as e:
        print(f"[Proactive Engine] Morning Greeting error: {e}")


async def continuous_fatigue_monitor_loop():
    """
    Background Fatigue Tracker:
    Tracks active working session and reminds boss to take breaks.
    """
    cooldown = 0
    interval = 10  # Har 10 seconds me system state check karega
    
    while True:
        try:
            await asyncio.sleep(interval)
            
            if cooldown > 0:
                cooldown -= interval
                continue
                
            # Update user system activity state
            is_fatigued = activity_tracker.update_and_check_fatigue(interval)
            
            if is_fatigued:
                fatigue_msg = (
                    "Boss, aap lagatar do ghante se screen dekh rahe hain. "
                    "Choti si break lijiye, aankhon ko rest dijiye aur thoda paani pee lijiye please."
                )
                await manager.broadcast({"status": "SPEAKING", "message": fatigue_msg})
                await tts.speak_async(fatigue_msg)
                await manager.broadcast({"status": "LISTEN_STANDBY"})
                
                # Active use par 30 minutes (1800s) ka notification cooldown set karein
                cooldown = 1800
                
        except Exception as e:
            print(f"[Proactive Engine] Fatigue Loop error: {e}")

async def continuous_battery_alert_loop():
    """
    Smart Battery Guard (Strict Reminding Mode):
    Har 20 seconds me battery percentage aur power status check karega.
    Low battery (<= 25%) hone par har 1% drop par boss ko bar-baar yaad dilayega.
    """
    last_alerted_percent = None  # Yaad rakhega ki aakhri baar kis percentage par alert diya tha
    high_alerted = False
    interval = 20  # Isko 20 seconds kiya hai taaki koi bhi percent drop miss na ho
    
    while True:
        try:
            await asyncio.sleep(interval)
            
            battery = psutil.sensors_battery()
            if battery is None:
                continue
                
            percent = battery.percent
            plugged = battery.power_plugged  # True agar charging connected hai
            
            # --- CASE 1: Battery Low (<= 25%) aur charger nahi laga hai ---
            if percent <= 25 and not plugged:
                # Agar is naye percentage par humne abhi tak alert nahi diya hai
                if percent != last_alerted_percent:
                    low_msg = (
                        f"Boss, aapki battery aur gir kar {percent} percent ho gayi hai! "
                        "Please ab toh charger laga lijiye, nahi toh system band ho jayega."
                    )
                    await manager.broadcast({"status": "SPEAKING", "message": low_msg})
                    await tts.speak_async(low_msg)
                    await manager.broadcast({"status": "LISTEN_STANDBY"})
                    
                    # Naye percentage ko save karein taaki is par dobara na bole, agle percent drop par hi bole
                    last_alerted_percent = percent
            
            # Reset Condition: Agar charger lag jaye ya battery charge hokar 30% se upar chali jaye
            elif percent > 30 or plugged:
                last_alerted_percent = None  # Tracker ko reset kar dein
                
            # --- CASE 2: Battery Full / High (>= 95%) aur charger abhi bhi laga hua hai ---
            if percent >= 95 and plugged:
                if not high_alerted:
                    high_msg = (
                        f"Boss, battery {percent} percent ho gayi hai aur charging abhi bhi on hai. "
                        "Battery health ko behtar rakhne ke liye aap charger unplug kar sakte hain."
                    )
                    await manager.broadcast({"status": "SPEAKING", "message": high_msg})
                    await tts.speak_async(high_msg)
                    await manager.broadcast({"status": "LISTEN_STANDBY"})
                    high_alerted = True  # Alert de diya, ab lock kar do
            
            elif percent < 90 or not plugged:
                high_alerted = False
                
        except Exception as e:
            print(f"[Proactive Engine] Battery Guard Loop error: {e}")


# --- BACKGROUND SHORT-TERM REMINDER ENGINE LOOP ---
async def continuous_reminder_engine_loop():
    """
    Continuous Short-term Reminder Engine:
    Checks for pending timers in the SQLite DB every 5 seconds.
    """
    from ai.memory import get_pending_reminders, mark_reminder_completed
    
    while True:
        try:
            await asyncio.sleep(5.0)
            
            # Thread safe call to SQLite check
            pending = await asyncio.to_thread(get_pending_reminders)
            
            for reminder_id, task in pending:
                reminder_speech = f"Boss, ek reminder hai. Aapne mujhe yaad dilane ke liye kaha tha ki: {task}."
                
                # Speak and broadcast update to frontend
                await manager.broadcast({"status": "SPEAKING", "message": reminder_speech})
                await tts.speak_async(reminder_speech)
                await manager.broadcast({"status": "LISTEN_STANDBY"})
                
                # Mark completed
                await asyncio.to_thread(mark_reminder_completed, reminder_id)
                
        except Exception as e:
            print(f"[Reminder Engine] Active loop error: {e}")


# --- MODERN FastAPI LIFESPAN MANAGEMENT -----
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # Initialize memory DB tables
    
    # Run dynamic background tasks
    monitor_task = asyncio.create_task(system_monitor_broadcast_loop())
    voice_task = asyncio.create_task(voice_listener_loop())
    
    # Run proactive background loops
    greeting_task = asyncio.create_task(proactive_greeting_check())
    fatigue_task = asyncio.create_task(continuous_fatigue_monitor_loop())
    battery_alert_task = asyncio.create_task(continuous_battery_alert_loop())
    
    # Run short-term reminder background task
    reminder_task = asyncio.create_task(continuous_reminder_engine_loop())
    
    # Auto launch dashboard path inside Chrome window
    def auto_launch_frontend():
        time.sleep(1.5)
        webbrowser.open("http://127.0.0.1:8000/")
        print("[Launcher] Dashboard automatically opened in Chrome.")
        
    asyncio.create_task(asyncio.to_thread(auto_launch_frontend))
    
    yield
    # Safely terminate tasks during shutdown
    monitor_task.cancel()
    voice_task.cancel()
    greeting_task.cancel()
    fatigue_task.cancel()
    battery_alert_task.cancel()
    reminder_task.cancel()
    
    try:
        await asyncio.gather(
            monitor_task, 
            voice_task, 
            greeting_task, 
            fatigue_task, 
            battery_alert_task,
            reminder_task,
            return_exceptions=True
        )
    except Exception:
        pass
    print("[Shutdown] Background telemetry threads completely closed.")

# Mount app context inside unified framework
app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- WEBSOCKET HANDLER FOR TYPING / SYSTEM EVENTS ---
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    print("UI connection accepted.")
    try:
        await websocket.send_json({"status": "CONNECTED", "message": "Uplink synchronized."})
        while True:
            raw_data = await websocket.receive_text()
            try:
                payload = json.loads(raw_data)
                command = payload.get("command", "").strip()
                if command:
                    print(f"[WebSocket Text Received]: '{command}'")
                    await manager.broadcast({"status": "HEARD", "text": command})
                    await manager.broadcast({"status": "PROCESSING"})
                    
                    # --- LATENCY FILLER INTEGRATION IN WEBSOCKET ---
                    await play_latency_filler_if_applicable(command)
                    
                    execution_result = await process_voice_command(command)
                    if execution_result:
                        await manager.broadcast({"status": "SPEAKING", "message": execution_result})
                        await tts.speak_async(execution_result)
                    
                    await manager.broadcast({"status": "LISTEN_STANDBY"})
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print("UI disconnected.")


# --- EXPLICIT EXPOSURE TO FRONTEND FILES ---
# This approach replaces wildcard root mount to prevent Starlette connection handler collisions.
@app.get("/")
async def get_index():
    return FileResponse("frontend/index.html")

@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return Response(status_code=204)

@app.get("/style.css")
async def get_style():
    return FileResponse("frontend/style.css")

@app.get("/script.js")
async def get_script():
    return FileResponse("frontend/script.js")

# Mount extra asset folders safely under localized parameters
if os.path.exists("assets"):
    app.mount("/assets", StaticFiles(directory="assets"), name="assets")
if os.path.exists("sounds"):
    app.mount("/sounds", StaticFiles(directory="sounds"), name="sounds")





