# J.A.R.V.I.S – Local Voice Assistant

> **Just A Rather Very Intelligent System** — 100% local, no paid APIs.

```
Voice → Whisper STT → Ollama LLM → Actions → pyttsx3 TTS → Voice
```

---

## Project Structure

```
jarvis/
├── main.py          # Orchestrator (entry point)
├── listener.py      # 🎙  Whisper speech-to-text
├── brain.py         # 🧠  Ollama LLM intent parser
├── actions.py       # ⚙️  Task executor
├── speaker.py       # 🔊  pyttsx3 text-to-speech
├── requirements.txt
└── README.md
```

---

## Prerequisites

| Tool | Version | Notes |
|------|---------|-------|
| Python | ≥ 3.10 | `python --version` |
| Ollama | latest | https://ollama.com |
| FFmpeg | any | Needed by Whisper |

---

## Step-by-Step Setup

### 1 – Install FFmpeg

**Windows:**
```powershell
winget install ffmpeg
# or download from https://ffmpeg.org/download.html and add to PATH
```

**macOS:**
```bash
brew install ffmpeg
```

**Linux:**
```bash
sudo apt install ffmpeg        # Debian/Ubuntu
sudo dnf install ffmpeg        # Fedora
```

---

### 2 – Install Ollama and pull a model

```bash
# Install (Linux/macOS)
curl -fsSL https://ollama.com/install.sh | sh

# Windows: download installer from https://ollama.com

# Pull your preferred model
ollama pull llama3       # ~4.7 GB  (recommended)
# or
ollama pull mistral      # ~4.1 GB

# Start the Ollama server (keep this running)
ollama serve
```

---

### 3 – Create Python virtual environment

```bash
cd jarvis
python -m venv .venv

# Activate
source .venv/bin/activate        # macOS/Linux
.venv\Scripts\activate           # Windows PowerShell
```

---

### 4 – Install Python dependencies

```bash
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

> **Linux only** – if sounddevice/pyttsx3 needs system libs:
> ```bash
> sudo apt install python3-pyaudio portaudio19-dev espeak espeak-ng libespeak-dev
> ```

---

### 5 – Run JARVIS

Make sure `ollama serve` is running in a separate terminal, then:

```bash
python main.py
```

---

## Usage

1. **Wait** for "JARVIS online. How can I assist you?"
2. **Say the wake word** followed by your command:

```
"Jarvis, what time is it?"
"Jarvis, open Chrome"
"Jarvis, open YouTube"
"Jarvis, search for Python tutorials"
"Jarvis, how much RAM am I using?"
"Jarvis, tell me a joke"
"Jarvis, create a file at ~/notes.txt with content hello world"
"Jarvis, run the command ls -la"
"Jarvis, open VS Code"
"Jarvis, what is the capital of Japan?"
"Jarvis, quit"
```

---

## Configuration

### Change LLM model (`brain.py`)
```python
MODEL_NAME = "mistral"   # or "llama3", "phi3", "gemma", etc.
```

### Change Whisper model size (`listener.py`)
| Model | Size | Speed | Accuracy |
|-------|------|-------|----------|
| `tiny` | 75 MB | fastest | lower |
| `base` | 150 MB | fast | good ✅ |
| `small` | 480 MB | medium | better |
| `medium` | 1.5 GB | slow | best |

```python
listener = Listener(model_size="base")  # in main.py
```

### Disable wake word (always-on mode)
In `main.py`, comment out the wake-word block:
```python
# if WAKE_WORD not in text:
#     continue
```

### Adjust microphone sensitivity (`listener.py`)
```python
SILENCE_THRESH = 0.01   # lower = more sensitive
MAX_SILENCE_S  = 2.0    # seconds of silence to stop recording
```

---

## Supported Actions

| Voice Command | Action |
|--------------|--------|
| "open chrome / vscode / terminal / notepad / calculator" | Launch app |
| "open youtube / github / google" | Open website |
| "search for ..." | Google search |
| "what time is it" | Tell time & date |
| "cpu / memory / disk usage" | System stats |
| "tell me a joke" | Random dev joke |
| "create a file at ~/x.txt" | Create file |
| "delete the file ~/x.txt" | Delete file |
| "run the command ..." | Shell command |
| Anything else | LLM reasoning / chat |

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| "Cannot reach Ollama" | Run `ollama serve` in a terminal |
| No audio input | Check microphone permissions & `sounddevice` |
| pyttsx3 no voice on Linux | `sudo apt install espeak` |
| Playwright not found | `pip install playwright && playwright install` |
| Whisper very slow | Use `model_size="tiny"` for faster (less accurate) STT |

---

## Architecture

```
main.py
  │
  ├─► listener.py   sounddevice records → Whisper transcribes
  │
  ├─► brain.py      text → Ollama (llama3) → JSON intent
  │
  ├─► actions.py    intent → OS/shell/browser actions
  │
  └─► speaker.py    text → pyttsx3 → audio
```

All processing is **fully local** — no data leaves your machine.
