"""
brain.py – LLM Intent-Understanding Module
Sends text to a locally-running Ollama model and returns a structured intent dict.
"""

import json
import re
import requests

# ── Config ────────────────────────────────────────────────────────────────────
OLLAMA_URL  = "http://localhost:11434/api/generate"
MODEL_NAME  = "llama3"          # change to "mistral" if you prefer
TIMEOUT_S   = 30

SYSTEM_PROMPT = """\
You are JARVIS, an AI assistant that interprets voice commands and returns structured intents.

Respond ONLY with a valid JSON object — no markdown, no extra text.

JSON schema:
{
  "action": "<action_type>",
  "parameters": { ... },
  "response": "<short natural-language reply to the user>"
}

Supported action types and their parameters:
- open_app          : { "app": "chrome|vscode|terminal|notepad|files|calculator" }
- run_command       : { "command": "<shell command string>" }
- create_file       : { "path": "<full path>", "content": "<file content>" }
- delete_file       : { "path": "<full path>" }
- open_website      : { "url": "<full URL including https://>" }
- web_search        : { "query": "<search query>" }
- browser_automate  : { "task": "<plain-english description of automation steps>" }
- system_info       : { "query": "cpu|memory|disk|os" }
- tell_time         : {}
- tell_joke         : {}
- general_chat      : { "message": "<original message>" }

Rules:
- Prefer the most specific action type.
- For ambiguous requests, use general_chat.
- URLs must begin with https:// .
- Always include a friendly "response" field.
"""


class Brain:
    """Wraps a local Ollama LLM to turn free-form text into structured intents."""

    def __init__(self, model: str = MODEL_NAME):
        self.model = model
        self._check_ollama()

    # ── public ────────────────────────────────────────────────────────────────

    def understand(self, text: str) -> dict:
        """Return a structured intent dict from natural-language text."""
        prompt = f'User command: "{text}"\n\nRespond with a JSON intent object.'
        raw    = self._query_ollama(prompt)
        return self._parse_intent(raw, text)

    # ── private ───────────────────────────────────────────────────────────────

    def _check_ollama(self):
        try:
            r = requests.get("http://localhost:11434/api/tags", timeout=5)
            if r.status_code == 200:
                models = [m["name"] for m in r.json().get("models", [])]
                print(f"[Brain] Ollama running. Available models: {models}")
            else:
                print("[Brain] ⚠  Ollama responded but may not be fully ready.")
        except requests.exceptions.ConnectionError:
            print("[Brain] ⚠  Cannot reach Ollama at localhost:11434.")
            print("        Make sure Ollama is running: `ollama serve`")

    def _query_ollama(self, prompt: str) -> str:
        payload = {
            "model" : self.model,
            "prompt": prompt,
            "system": SYSTEM_PROMPT,
            "stream": False,
            "options": {
                "temperature": 0.2,
                "num_predict": 512,
            },
        }
        try:
            r = requests.post(OLLAMA_URL, json=payload, timeout=TIMEOUT_S)
            r.raise_for_status()
            return r.json().get("response", "")
        except requests.exceptions.Timeout:
            return '{"action":"general_chat","parameters":{"message":"timeout"},"response":"Sorry, I timed out thinking about that."}'
        except Exception as e:
            return f'{{"action":"general_chat","parameters":{{}},"response":"LLM error: {e}"}}'

    def _parse_intent(self, raw: str, original: str) -> dict:
        """Extract JSON from LLM output, with fallback."""
        # Try to find a JSON block anywhere in the response
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass

        # Fallback intent
        return {
            "action": "general_chat",
            "parameters": {"message": original},
            "response": raw.strip() or "I didn't quite understand that.",
        }
