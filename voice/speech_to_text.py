# voice/speech_to_text.py
import os
import json
import time
import speech_recognition as sr
import audioop  # Built-in Python library for real-time audio analysis

# Vosk imports check
try:
    from vosk import Model, KaldiRecognizer
    import pyaudio
    VOSK_AVAILABLE = True
except ImportError:
    VOSK_AVAILABLE = False

class SpeechToText:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        
        # --- ULTRA FAST & CLEAR MIC OPTIMIZATIONS ---
        self.recognizer.energy_threshold = 3000  
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.dynamic_energy_adjustment_damping = 0.15
        self.recognizer.dynamic_energy_ratio = 1.5
        self.recognizer.pause_threshold = 0.5  
        self.recognizer.phrase_threshold = 0.2
        self.recognizer.non_speaking_duration = 0.3 
        
        self.calibrated = False  # One-time calibration checker

        # Vosk path configuration
        self.vosk_model_path = os.path.join("models", "vosk")
        self.vosk_model = None
        self.vosk_rec = None
        self.pyaudio_stream = None
        self.pyaudio_instance = None

    def _init_vosk_engine(self):
        """Offline engine launch helper."""
        if not VOSK_AVAILABLE:
            print("[STT Warning] Vosk ya PyAudio installed nahi hai.")
            return False
            
        if self.vosk_model is None:
            if os.path.exists(self.vosk_model_path):
                try:
                    print("[STT] Loading Vosk Offline Model...")
                    self.vosk_model = Model(self.vosk_model_path)
                    self.vosk_rec = KaldiRecognizer(self.vosk_model, 16000)
                    
                    self.pyaudio_instance = pyaudio.PyAudio()
                    self.pyaudio_stream = self.pyaudio_instance.open(
                        format=pyaudio.paInt16, 
                        channels=1, 
                        rate=16000, 
                        input=True, 
                        frames_per_buffer=2000 # Smaller buffer for reduced latency
                    )
                    self.pyaudio_stream.start_stream()
                    print("[STT] Vosk Offline Engine ready.")
                except Exception as e:
                    print(f"[STT Offline Error]: {e}")
                    return False
            else:
                return False
        return True

    def listen_offline(self) -> str:
        """Phrase validation loop with real-time RMS interruption checks."""
        if not self._init_vosk_engine():
            return ""
            
        print("Listening (Vosk Offline)... Speak now")
        start_time = time.time()
        timeout_limit = 6  
        
        # Safe import of global tts instance to avoid circular imports
        try:
            from voice.text_to_speech import tts
        except ImportError:
            tts = None
        
        while time.time() - start_time < timeout_limit:
            try:
                # Read raw microphone data chunks
                data = self.pyaudio_stream.read(1000, exception_on_overflow=False)
                if len(data) == 0:
                    continue
                
                # --- INTERRUPT TRIGGER (Vosk Offline) ---
                if tts:
                    # Safe check if pygame music is playing over speakers
                    import pygame
                    is_speaking = pygame.mixer.get_init() and pygame.mixer.music.get_busy()
                    
                    # Agar Dexter khud speaker par bol rahi hai, toh feedback se tts.stop() na ho
                    if not is_speaking:
                        # width=2 states 16-bit sound
                        rms = audioop.rms(data, 2)
                        if rms > 2500:  # High sensitivity safety (changed 1500 to 2500)
                            # Jaise hi user bolna shuru kare, playback ko turant mute karein
                            tts.stop()
                    
                if self.vosk_rec.AcceptWaveform(data):
                    result = json.loads(self.vosk_rec.Result())
                    text = result.get("text", "").strip()
                    if text:
                        print(f"-> Vosk Heard: '{text}'")
                        return text
            except Exception as e:
                print(f"[Offline STT Error]: {e}")
                break
        return ""

    def listen(self) -> str:
        offline_fallback = False
        
        # --- FIXED: REMOVED AGGRESSIVE MIC-OPEN TTS.STOP() ---
        # Pehle mic open hote hi bina sune tts.stop() ho jata tha, jise ab band kar diya hai.
        # Ab hum asani se continuous proactive loops/reminders background me bina interruption ke sunn payenge.
        
        try:
            with sr.Microphone() as source:
                print("\nListening (Google Online - Indian Accent)... Speak now")
                
                if not self.calibrated:
                    print("[STT] Calibrating ambient background sound...")
                    self.recognizer.adjust_for_ambient_noise(source, duration=0.8)
                    self.calibrated = True
                
                audio = self.recognizer.listen(source, timeout=6, phrase_time_limit=5)
            
            text = self.recognizer.recognize_google(audio, language="en-IN")
            return text.lower()
            
        except sr.WaitTimeoutError:
            return ""
        except sr.UnknownValueError:
            return ""
        except sr.RequestError:
            print("[STT] Internet Issue! Fallback automatic offline mode...")
            offline_fallback = True
        except Exception as e:
            print(f"STT Error: {str(e)}. Falling back offline...")
            offline_fallback = True

        if offline_fallback:
            return self.listen_offline()
            
        return ""

stt = SpeechToText()








