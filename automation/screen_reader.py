# automation/screen_reader.py
import os
import asyncio
import ctypes
import io
import re
import pyautogui
from PIL import ImageGrab, Image
from google import genai
from google.genai import types

def copy_to_clipboard(text: str):
    """Native Windows Clipboard writer using ctypes."""
    try:
        CF_UNICODETEXT = 13
        ctypes.windll.user32.OpenClipboard(0)
        ctypes.windll.user32.EmptyClipboard()
        hCd = ctypes.windll.kernel32.GlobalAlloc(2, len(text.encode('utf-16-le')) + 2)
        pchData = ctypes.windll.kernel32.GlobalLock(hCd)
        ctypes.cdll.msvcrt.wcscpy(ctypes.c_wchar_p(pchData), text)
        ctypes.windll.kernel32.GlobalUnlock(hCd)
        ctypes.windll.user32.SetClipboardData(CF_UNICODETEXT, hCd)
        ctypes.windll.user32.CloseClipboard()
        print("[Clipboard] Copied extracted text successfully.")
    except Exception as e:
        print(f"[Clipboard Error] Copy failed: {e}")

async def analyze_active_screen(api_key: str, model_name: str, query: str = None) -> str:
    """
    Captures, compresses in-memory, and analyzes the screen instantly.
    If the query is about 'wallpaper', it will automatically minimize all windows, 
    take the shot, and instantly restore them without disrupting the user's workspace.
    """
    try:
        loop = asyncio.get_running_loop()
        query_lower = query.lower() if query else ""
        
        # --- SMART WALLPAPER DECK DETECTION (WIN+D TOGGLE) ---
        is_wallpaper_query = any(w in query_lower for w in ["wallpaper", "background", "character"])
        
        if is_wallpaper_query:
            # Silently show desktop
            pyautogui.hotkey('win', 'd')
            # Wait for 400ms for smooth windows drop animation
            await asyncio.sleep(0.4)

        # Capture & Compress Image in Memory
        def capture_and_compress():
            raw_img = ImageGrab.grab()
            raw_img.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
            buffer = io.BytesIO()
            raw_img.convert("RGB").save(buffer, format="JPEG", quality=55)
            buffer.seek(0)
            return Image.open(buffer)

        screen_img = await loop.run_in_executor(None, capture_and_compress)
        
        # Instantly restore developer's workspace back on top
        if is_wallpaper_query:
            pyautogui.hotkey('win', 'd')
        
        # Initialize Gemini client
        client = genai.Client(
            api_key=api_key,
            http_options={"api_version": "v1"}
        )
        
        # Capability 3: OCR Text Extraction Trigger
        if any(w in query_lower for w in ["extract", "copy", "ocr", "text padho", "image ka text", "text copy"]):
            prompt = (
                "Extract all visible text in this capture. "
                "Provide ONLY the raw extracted text directly without any conversational remarks or notes."
            )
            
            def run_ocr():
                response = client.models.generate_content(model=model_name, contents=[screen_img, prompt])
                return response.text
            
            extracted_text = await loop.run_in_executor(None, run_ocr)
            
            if extracted_text and extracted_text.strip():
                await loop.run_in_executor(None, copy_to_clipboard, extracted_text.strip())
                return "Ji boss, maine screen par dikh raha saara text extract karke aapke clipboard me copy kar diya hai."
            return "Boss, mujhe screen par koi readable text nahi mila."
            
        # Capability 2: Code & Error Debugger Trigger
        elif any(w in query_lower for w in ["error", "bug", "debug", "issue", "resolve", "code check"]):
            prompt = (
                "You are an expert debugger. Look at this active screen capture (which could be a code editor or terminal). "
                "Locate the error, traceback, or compilation bug. "
                "Identify: 1) The exact error message, 2) The file name and line number if visible. "
                "Then, explain the cause of the error and give a clear, step-by-step resolution "
                "in warm, friendly Hinglish, addressing the user strictly as 'boss'. "
                "Keep the entire response very concise, structured, and under 3 short sentences."
            )
            
        # Capability 1: General Screen Explainer (Default)
        else:
            prompt = (
                "Describe what is currently visible on this active screen in friendly Hinglish for boss. "
                "Focus ONLY on the primary active app window or the desktop wallpaper if visible. Do not list system details. "
                "Keep the response strictly under 2 short sentences."
            )

        # Run Visual Inference Call
        def run_inference():
            response = client.models.generate_content(model=model_name, contents=[screen_img, prompt])
            return response.text

        speech_response = await loop.run_in_executor(None, run_inference)
        
        # Strip markdown symbols
        speech_response = re.sub(r'[*#_`~]', '', speech_response)
        speech_response = re.sub(r'\s+', ' ', speech_response).strip()
        
        return speech_response

    except Exception as e:
        print(f"[Screen Reader Error] Vision analysis failed: {e}")
        return "Sorry boss, screen analyze karne me error aaya."