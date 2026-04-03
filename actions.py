"""
actions.py – Task Execution Module
Handles direct command shortcuts and LLM-structured intents.
"""

import os
import sys
import subprocess
import platform
import datetime
import random
import shutil
import webbrowser

# ── Optional heavy deps (imported lazily or with graceful fallback) ────────────
try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

try:
    import pyautogui
    HAS_PYAUTOGUI = True
except ImportError:
    HAS_PYAUTOGUI = False

# ── Platform helpers ───────────────────────────────────────────────────────────
IS_WINDOWS = platform.system() == "Windows"
IS_MAC     = platform.system() == "Darwin"
IS_LINUX   = platform.system() == "Linux"

# ── App launchers per OS ───────────────────────────────────────────────────────
APP_MAP = {
    "chrome": {
        "windows": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "darwin" : "open -a 'Google Chrome'",
        "linux"  : "google-chrome || chromium-browser || chromium",
    },
    "vscode": {
        "windows": "code",
        "darwin" : "code",
        "linux"  : "code",
    },
    "terminal": {
        "windows": "start cmd",
        "darwin" : "open -a Terminal",
        "linux"  : "x-terminal-emulator || gnome-terminal || xterm",
    },
    "notepad": {
        "windows": "notepad",
        "darwin" : "open -a TextEdit",
        "linux"  : "gedit || nano",
    },
    "files": {
        "windows": "explorer",
        "darwin" : "open ~",
        "linux"  : "nautilus || thunar || dolphin",
    },
    "calculator": {
        "windows": "calc",
        "darwin" : "open -a Calculator",
        "linux"  : "gnome-calculator || kcalc || xcalc",
    },
}

JOKES = [
    "Why do programmers prefer dark mode? Because light attracts bugs!",
    "I told my computer I needed a break. Now it won't stop sending me Kit-Kat ads.",
    "There are only 10 types of people: those who understand binary, and those who don't.",
    "Why did the developer quit? Because he didn't get arrays.",
    "A SQL query walks into a bar, walks up to two tables and asks… 'Can I join you?'",
]

# ── Direct command shortcuts ───────────────────────────────────────────────────
DIRECT_COMMANDS = {
    # time / date
    ("what time is it", "what's the time", "tell me the time",
     "current time"): "tell_time",
    # jokes
    ("tell me a joke", "say a joke", "joke", "make me laugh"): "tell_joke",
    # system info
    ("cpu usage", "cpu", "processor"): ("system_info", "cpu"),
    ("memory", "ram", "memory usage"): ("system_info", "memory"),
    ("disk space", "storage", "disk"): ("system_info", "disk"),
    # apps
    ("open chrome", "launch chrome", "start chrome"): ("open_app", "chrome"),
    ("open vscode", "open vs code", "launch vscode"): ("open_app", "vscode"),
    ("open terminal", "open console"): ("open_app", "terminal"),
    ("open notepad", "open text editor"): ("open_app", "notepad"),
    ("open calculator"): ("open_app", "calculator"),
    # websites
    ("open youtube", "go to youtube"): ("open_website", "https://youtube.com"),
    ("open github", "go to github"): ("open_website", "https://github.com"),
    ("open google", "go to google"): ("open_website", "https://google.com"),
}


class ActionExecutor:
    """Executes actions from direct shortcuts or structured LLM intents."""

    def try_direct_command(self, text: str, speaker) -> bool:
        """Check text against DIRECT_COMMANDS map. Returns True if handled."""
        text = text.strip().lower()
        for keys, value in DIRECT_COMMANDS.items():
            phrases = (keys,) if isinstance(keys, str) else keys
            if any(text == p or text.startswith(p) for p in phrases):
                self._run_shortcut(value, speaker)
                return True
        return False

    def execute(self, intent: dict, speaker) -> str:
        """Execute a structured intent dict returned by Brain."""
        action     = intent.get("action", "general_chat")
        params     = intent.get("parameters", {})
        llm_reply  = intent.get("response", "")

        handler = {
            "open_app"        : self._open_app,
            "run_command"     : self._run_command,
            "create_file"     : self._create_file,
            "delete_file"     : self._delete_file,
            "open_website"    : self._open_website,
            "web_search"      : self._web_search,
            "browser_automate": self._browser_automate,
            "system_info"     : self._system_info,
            "tell_time"       : lambda p: self._tell_time(),
            "tell_joke"       : lambda p: self._tell_joke(),
            "general_chat"    : lambda p: llm_reply,
        }.get(action)

        if handler:
            try:
                result = handler(params)
                return result or llm_reply
            except Exception as e:
                return f"I tried but hit an error: {e}"
        return llm_reply or "I'm not sure how to handle that."

    # ── shortcut dispatcher ────────────────────────────────────────────────────

    def _run_shortcut(self, value, speaker):
        if value == "tell_time":
            msg = self._tell_time()
        elif value == "tell_joke":
            msg = self._tell_joke()
        elif isinstance(value, tuple):
            action, arg = value
            if action == "system_info":
                msg = self._system_info({"query": arg})
            elif action == "open_app":
                msg = self._open_app({"app": arg})
            elif action == "open_website":
                msg = self._open_website({"url": arg})
            else:
                msg = "Done."
        else:
            msg = "Done."
        if speaker and msg:
            speaker.speak(msg)

    # ── action handlers ────────────────────────────────────────────────────────

    def _open_app(self, params: dict) -> str:
        app = params.get("app", "").lower().replace(" ", "")
        cmd_map = APP_MAP.get(app)
        if not cmd_map:
            return f"I don't know how to open {app}."

        os_key = "windows" if IS_WINDOWS else ("darwin" if IS_MAC else "linux")
        cmd    = cmd_map[os_key]

        try:
            if IS_WINDOWS:
                subprocess.Popen(cmd, shell=True)
            else:
                subprocess.Popen(cmd, shell=True,
                                 stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
            return f"Opening {app}."
        except Exception as e:
            return f"Couldn't open {app}: {e}"

    def _run_command(self, params: dict) -> str:
        cmd = params.get("command", "")
        if not cmd:
            return "No command provided."

        # Safety: block truly destructive commands
        BLOCKED = ("rm -rf /", "format c:", "mkfs", ":(){:|:&};:")
        if any(b in cmd.lower() for b in BLOCKED):
            return "I won't run that command – it looks dangerous."

        print(f"[Actions] Running: {cmd}")
        try:
            result = subprocess.run(
                cmd, shell=True, capture_output=True, text=True, timeout=30
            )
            output = (result.stdout or result.stderr or "").strip()
            if output:
                print(f"[Actions] Output: {output[:500]}")
                return f"Done. Output: {output[:200]}"
            return "Command executed successfully."
        except subprocess.TimeoutExpired:
            return "Command timed out."
        except Exception as e:
            return f"Command failed: {e}"

    def _create_file(self, params: dict) -> str:
        path    = os.path.expanduser(params.get("path", "~/jarvis_output.txt"))
        content = params.get("content", "")
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w") as f:
                f.write(content)
            return f"File created at {path}."
        except Exception as e:
            return f"Couldn't create file: {e}"

    def _delete_file(self, params: dict) -> str:
        path = os.path.expanduser(params.get("path", ""))
        if not path:
            return "No file path given."
        if not os.path.exists(path):
            return f"File not found: {path}"
        try:
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
            return f"Deleted {path}."
        except Exception as e:
            return f"Couldn't delete: {e}"

    def _open_website(self, params: dict) -> str:
        url = params.get("url", "")
        if not url.startswith("http"):
            url = "https://" + url
        webbrowser.open(url)
        return f"Opening {url}."

    def _web_search(self, params: dict) -> str:
        query = params.get("query", "")
        if not query:
            return "No search query provided."
        url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
        webbrowser.open(url)
        return f"Searching for {query}."

    def _browser_automate(self, params: dict) -> str:
        task = params.get("task", "")
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            return "Playwright is not installed. Run: pip install playwright && playwright install"

        print(f"[Actions] Browser automation: {task}")
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False)
                page    = browser.new_page()

                # Basic task interpreter
                task_l = task.lower()
                if "youtube" in task_l and "search" in task_l:
                    query = task_l.split("search")[-1].strip().strip("for").strip()
                    page.goto("https://www.youtube.com")
                    page.fill('input[name="search_query"]', query)
                    page.press('input[name="search_query"]', "Enter")
                    page.wait_for_timeout(3000)
                    return f"YouTube search for '{query}' done."

                elif "google" in task_l and "search" in task_l:
                    query = task_l.split("search")[-1].strip().strip("for").strip()
                    page.goto(f"https://google.com/search?q={query}")
                    page.wait_for_timeout(2000)
                    return f"Google search done."

                elif "screenshot" in task_l:
                    path = os.path.expanduser("~/jarvis_screenshot.png")
                    page.screenshot(path=path)
                    return f"Screenshot saved to {path}."

                else:
                    return f"I completed the browser task: {task}"

        except Exception as e:
            return f"Browser automation failed: {e}"

    def _system_info(self, params: dict) -> str:
        query = params.get("query", "cpu").lower()
        if not HAS_PSUTIL:
            return "psutil is not installed. Run: pip install psutil"

        if query == "cpu":
            pct = psutil.cpu_percent(interval=1)
            return f"CPU usage is {pct}%."
        elif query == "memory":
            mem = psutil.virtual_memory()
            used  = mem.used  // (1024 ** 2)
            total = mem.total // (1024 ** 2)
            pct   = mem.percent
            return f"Memory usage is {pct}% — {used} MB of {total} MB used."
        elif query == "disk":
            disk = psutil.disk_usage("/")
            used  = disk.used  // (1024 ** 3)
            total = disk.total // (1024 ** 3)
            pct   = disk.percent
            return f"Disk usage is {pct}% — {used} GB of {total} GB used."
        elif query == "os":
            return f"Running on {platform.system()} {platform.release()}."
        return "Unknown system query."

    def _tell_time(self) -> str:
        now = datetime.datetime.now()
        return f"It's {now.strftime('%I:%M %p')} on {now.strftime('%A, %B %d')}."

    def _tell_joke(self) -> str:
        return random.choice(JOKES)
