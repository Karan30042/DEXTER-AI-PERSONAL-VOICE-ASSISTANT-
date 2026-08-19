#text_to_speech.py
import os
import socket
import asyncio
import time
import edge_tts
import pygame

try:
    import pyttsx3
    PYTTSX_AVAILABLE = True
except ImportError:
    PYTTSX_AVAILABLE = False

# --- NETWORK STATE CACHE TO PREVENT FALSE OFFLINE FALLBACKS ---
_last_online_check_time = 0.0
_cached_online_state = True

def is_system_online() -> bool:
    """
    Highly reliable cached connection check.
    Saves CPU threads and avoids false offline triggers due to tight timeouts.
    """
    global _last_online_check_time, _cached_online_state
    current_time = time.time()
    
    # Check network state every 10 seconds, otherwise read instantly from cache (0ms latency)
    if current_time - _last_online_check_time > 10.0:
        _last_online_check_time = current_time
        try:
            # 1.0 second timeout prevents false-positives under CPU spikes
            socket_instance = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            socket_instance.settimeout(1.0)
            socket_instance.connect(("8.8.8.8", 53))
            socket_instance.close()
            _cached_online_state = True
        except Exception:
            _cached_online_state = False
            
    return _cached_online_state


class TTS_Engine:
    def __init__(self):
        # Pygame mixer initialize check
        if not pygame.mixer.get_init():
            pygame.mixer.init()
            
        self.voice = "hi-IN-SwaraNeural" 
        self.temp_file = "sounds/temp_speech.mp3"
        os.makedirs("sounds", exist_ok=True)
        
        self.offline_engine = None
        if PYTTSX_AVAILABLE:
            try:
                self.offline_engine = pyttsx3.init()
                voices = self.offline_engine.getProperty('voices')
                for v in voices:
                    if "zira" in v.name.lower() or "female" in v.name.lower():
                        self.offline_engine.setProperty('voice', v.id)
                        break
                self.offline_engine.setProperty('rate', 175)
            except Exception:
                pass

    def stop(self):
        """
        Instantly stops any active TTS audio playback and releases file locks.
        """
        try:
            if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
                pygame.mixer.music.stop()
                pygame.mixer.music.unload()  # Releases the MP3 file lock immediately
                print("[TTS] Playback stopped instantly by user interruption.")
        except Exception as e:
            print(f"[TTS] Error stopping audio: {e}")

    def speak_offline(self, text: str):
        """Fallback standard system voice."""
        if self.offline_engine:
            print(f"[TTS Offline]: Speaking -> '{text}'")
            try:
                self.offline_engine.say(text)
                self.offline_engine.runAndWait()
            except Exception as e:
                print(f"[TTS Offline Error]: {e}")
        else:
            print(f"[TTS Offline Warning] Output: {text}")

    async def speak_async(self, text: str):
        """Neural TTS engine with cached dynamic network checks."""
        # Fast cached status lookup
        if not is_system_online():
            print("[TTS] Router offline. Playing direct standard system voice.")
            await asyncio.to_thread(self.speak_offline, text)
            return

        print(f"[TTS] Speaking (AI Neural): '{text}'")
        try:
            self.stop()  # Stop any previous playing speech before starting new

            communicate = edge_tts.Communicate(text, self.voice)
            await communicate.save(self.temp_file)

            pygame.mixer.music.load(self.temp_file)
            pygame.mixer.music.play()

            # Active playback loop
            while pygame.mixer.music.get_busy():
                await asyncio.sleep(0.05)
                
            pygame.mixer.music.unload()

            if os.path.exists(self.temp_file):
                try:
                    os.remove(self.temp_file)
                except Exception:
                    pass

        except Exception:
            await asyncio.to_thread(self.speak_offline, text)

    def speak(self, text: str):
        """Fallback synchronous handler."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.run_coroutine_threadsafe(self.speak_async(text), loop)
            else:
                loop.run_until_complete(self.speak_async(text))
        except Exception:
            self.speak_offline(text)

# Global unified instance
tts = TTS_Engine()


