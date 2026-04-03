"""
listener.py – Voice Input Module
Uses sounddevice + scipy to record audio, then Whisper for STT.
"""

import io
import numpy as np
import sounddevice as sd
import scipy.io.wavfile as wav
import whisper

# ── Config ────────────────────────────────────────────────────────────────────
SAMPLE_RATE    = 16_000   # Hz  (Whisper expects 16 kHz)
SILENCE_THRESH = 0.01     # RMS threshold below which we consider silence
MAX_SILENCE_S  = 2.0      # seconds of silence before we stop recording
MAX_DURATION_S = 15.0     # hard cap per utterance
CHUNK_DURATION = 0.3      # seconds per audio chunk


class Listener:
    """Records from the microphone and transcribes with OpenAI Whisper (local)."""

    def __init__(self, model_size: str = "base"):
        print(f"[Listener] Loading Whisper model '{model_size}' …")
        self.model       = whisper.load_model(model_size)
        self.sample_rate = SAMPLE_RATE
        print("[Listener] Whisper ready.")

    # ── public ────────────────────────────────────────────────────────────────

    def listen(self) -> str:
        """Block until speech is detected, record until silence, return text."""
        audio = self._record_until_silence()
        if audio is None or len(audio) == 0:
            return ""
        return self._transcribe(audio)

    # ── private ───────────────────────────────────────────────────────────────

    def _record_until_silence(self) -> np.ndarray | None:
        chunk_size   = int(self.sample_rate * CHUNK_DURATION)
        max_chunks   = int(MAX_DURATION_S / CHUNK_DURATION)
        silence_max  = int(MAX_SILENCE_S  / CHUNK_DURATION)

        frames         = []
        silence_count  = 0
        speaking       = False

        print("[Listener] 🎙  Ready – speak now …", end="", flush=True)

        with sd.InputStream(samplerate=self.sample_rate,
                            channels=1,
                            dtype="float32") as stream:
            for _ in range(max_chunks):
                chunk, _ = stream.read(chunk_size)
                chunk    = chunk.flatten()
                rms      = float(np.sqrt(np.mean(chunk ** 2)))

                if rms > SILENCE_THRESH:
                    speaking = True
                    silence_count = 0
                    frames.append(chunk)
                    print(".", end="", flush=True)
                elif speaking:
                    frames.append(chunk)
                    silence_count += 1
                    if silence_count >= silence_max:
                        break   # enough silence after speech → done

        print()  # newline

        if not frames:
            return None

        return np.concatenate(frames)

    def _transcribe(self, audio: np.ndarray) -> str:
        """Run Whisper on a float32 numpy array at 16 kHz."""
        # Whisper wants float32 in [-1, 1]
        audio = audio.astype(np.float32)

        result = self.model.transcribe(audio, language="en", fp16=False)
        return result.get("text", "").strip()
