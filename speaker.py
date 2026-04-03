"""
speaker.py – Text-to-Speech Module
Uses pyttsx3 for fully local TTS (no internet required).
"""

import threading

try:
    import pyttsx3
    HAS_PYTTSX3 = True
except ImportError:
    HAS_PYTTSX3 = False
    print("[Speaker] ⚠  pyttsx3 not found — TTS disabled. Install: pip install pyttsx3")


# ── Config ────────────────────────────────────────────────────────────────────
VOICE_RATE   = 185   # words per minute  (default ~200)
VOICE_VOLUME = 0.95  # 0.0 – 1.0
# Set VOICE_INDEX to None for system default, or e.g. 0 / 1 to pick a voice
VOICE_INDEX  = None


class Speaker:
    """Wraps pyttsx3 for non-blocking text-to-speech output."""

    def __init__(self):
        self._engine = None
        self._lock   = threading.Lock()

        if not HAS_PYTTSX3:
            return

        try:
            self._engine = pyttsx3.init()
            self._engine.setProperty("rate",   VOICE_RATE)
            self._engine.setProperty("volume", VOICE_VOLUME)
            self._set_voice()
            print("[Speaker] pyttsx3 TTS ready.")
        except Exception as e:
            print(f"[Speaker] Could not initialise pyttsx3: {e}")
            self._engine = None

    # ── public ────────────────────────────────────────────────────────────────

    def speak(self, text: str):
        """Speak text aloud (blocking until finished)."""
        print(f"[JARVIS] {text}")

        if not self._engine:
            return   # TTS unavailable – text already printed above

        with self._lock:
            try:
                self._engine.say(text)
                self._engine.runAndWait()
            except RuntimeError:
                # Engine loop already running — restart it
                try:
                    self._engine.endLoop()
                    self._engine.say(text)
                    self._engine.runAndWait()
                except Exception:
                    pass
            except Exception as e:
                print(f"[Speaker] TTS error: {e}")

    def list_voices(self):
        """Print all available voices (useful for picking VOICE_INDEX)."""
        if not self._engine:
            print("[Speaker] Engine not available.")
            return
        voices = self._engine.getProperty("voices")
        for i, v in enumerate(voices):
            print(f"  [{i}] id={v.id}  name={v.name}  lang={v.languages}")

    # ── private ───────────────────────────────────────────────────────────────

    def _set_voice(self):
        if self._engine is None:
            return
        voices = self._engine.getProperty("voices")
        if not voices:
            return

        if VOICE_INDEX is not None and VOICE_INDEX < len(voices):
            self._engine.setProperty("voice", voices[VOICE_INDEX].id)
            return

        # Auto-select: prefer a "male" / "english" voice if available
        for v in voices:
            name = (v.name or "").lower()
            if "david" in name or "daniel" in name or "alex" in name:
                self._engine.setProperty("voice", v.id)
                return
