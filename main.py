"""
JARVIS - Local Voice Assistant
Entry point: orchestrates listener → brain → actions → speaker
"""

import time
import sys
from listener import Listener
from brain import Brain
from actions import ActionExecutor
from speaker import Speaker

WAKE_WORD = "jarvis"

def main():
    print("""
    ╔══════════════════════════════════════╗
    ║         J.A.R.V.I.S Online          ║
    ║   Just A Rather Very Intelligent    ║
    ║            System v1.0              ║
    ╚══════════════════════════════════════╝
    """)

    listener   = Listener()
    brain      = Brain()
    executor   = ActionExecutor()
    speaker    = Speaker()

    speaker.speak("JARVIS online. How can I assist you?")
    print("[JARVIS] Listening for wake word: 'jarvis'  |  Say 'quit' or 'exit' to stop.\n")

    while True:
        try:
            # ── Step 1: capture audio ──────────────────────────────────────
            print("[Listener] Waiting for audio...")
            raw_text = listener.listen()

            if not raw_text:
                continue

            text = raw_text.strip().lower()
            print(f"[Listener] Heard: \"{raw_text}\"")

            # ── Step 2: wake-word gate (optional – comment out to always-on) ─
            if WAKE_WORD not in text:
                print(f"[Listener] No wake word detected, ignoring.\n")
                continue

            # Strip the wake word itself before sending to LLM
            command = text.replace(WAKE_WORD, "").strip()

            if not command:
                speaker.speak("Yes? How can I help?")
                continue

            if command in ("quit", "exit", "shutdown", "goodbye"):
                speaker.speak("Shutting down. Goodbye!")
                sys.exit(0)

            # ── Step 3: quick command map (no LLM needed) ──────────────────
            handled = executor.try_direct_command(command, speaker)
            if handled:
                continue

            # ── Step 4: LLM intent understanding ──────────────────────────
            print("[Brain] Sending to LLM...")
            intent = brain.understand(command)
            print(f"[Brain] Intent: {intent}")

            # ── Step 5: execute intent ─────────────────────────────────────
            response = executor.execute(intent, speaker)

            # ── Step 6: speak response ─────────────────────────────────────
            if response:
                speaker.speak(response)

            print()

        except KeyboardInterrupt:
            print("\n[JARVIS] Interrupted by user.")
            speaker.speak("Goodbye!")
            sys.exit(0)
        except Exception as e:
            print(f"[ERROR] {e}")
            speaker.speak("I encountered an error. Please try again.")


if __name__ == "__main__":
    main()
