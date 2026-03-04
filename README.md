# AI Screen Companion

> A lightweight desktop application that watches your screen in real time and converses with you using a vision-capable LLM — powered by the [Groq API](https://console.groq.com).

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![Groq](https://img.shields.io/badge/Powered%20by-Groq%20API-orange)

---

## Overview

**AI Screen Companion** is a desktop productivity tool that periodically captures your screen, sends it to a vision-capable language model (via Groq), and delivers short, context-aware observations directly in a chat window. You can also message it at any time — it will reference what's currently on your screen as silent context when formulating a reply.

Think of it as a co-pilot that actually sees what you're working on.

---

## Features

| Feature | Description |
|---|---|
| **Periodic Screen Analysis** | Automatically captures and analyzes your screen at a configurable interval |
| **Vision-Capable LLM** | Uses `meta-llama/llama-4-scout-17b-16e-instruct` for image understanding |
| **Interactive Chat** | Send messages at any time; the AI uses your current screen as silent context |
| **Smart Silence** | The model skips observations when there's nothing useful to say |
| **Hallucination Filter** | Built-in garbage detection filters out malformed or repetitive model output |
| **Text Fallback** | Falls back to `llama-3.3-70b-versatile` (text-only) if vision returns unusable output |
| **Dark UI** | Clean, dark-themed interface built with `tkinter` |

---

## Project Structure

```
ai-screen-companion/
│
├── ai_screen_companion.py   # Main application — all logic and UI in one file
├── requirements.txt         # Python dependencies
└── README.md                # This file
```

### Key Components

#### `AIScreenCompanion` (class)
The core application class. Initializes the `tkinter` window and owns all state.

| Attribute | Type | Purpose |
|---|---|---|
| `conversation_history` | `list` | Rolling buffer of user/assistant turns sent to the API |
| `screen_history` | `list` | Short descriptions of recent screen observations (last 5) |
| `screenshot_interval` | `int` | Seconds between automatic screen captures (default: 30) |
| `is_monitoring` | `bool` | Controls whether the background monitoring loop is running |

#### `monitoring_loop()` (method)
Runs in a background daemon thread. Polls `time.time()` every second and fires `analyze_screen()` once the configured interval has elapsed.

#### `analyze_screen()` (method)
Captures a screenshot → base64-encodes it → sends it to the Groq vision model → filters the response → optionally displays it in the chat. Uses `screen_history` to give the model context about what changed.

#### `get_text_response()` (method)
Triggered when the user sends a manual message. Captures a screenshot silently (used as context only, never commented on) and calls the Groq API with the full conversation history.

#### `is_garbage()` (method)
Heuristic filter applied to every model response before display. Rejects output that:
- Contains a high ratio of unusual Unicode characters
- Has fewer than 40% normal alphabetic characters
- Shows word-repetition loops (> 60% duplicate words)

---

## Getting Started

### Prerequisites

- Python **3.8** or higher
- A **Groq API key** — get one free at [console.groq.com](https://console.groq.com)

### Installation

**1. Clone the repository**
```bash
git clone https://github.com/Korbut-Serhii/AI-Screen-Companion
cd ai-screen-companion
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Run the application**
```bash
python ai_screen_companion.py
```

### `requirements.txt`
```
groq>=0.9.0
Pillow>=10.0.0
```

> **Note:** `tkinter` is included with the standard Python distribution on Windows and macOS. On Linux, you may need to install it separately:
> ```bash
> sudo apt-get install python3-tk
> ```

---

## Configuration

All settings are accessible from the UI at runtime:

| Setting | Default | Description |
|---|---|---|
| **Groq API Key** | *(required)* | Your personal Groq API key |
| **Interval (sec)** | `30` | How often the screen is analyzed automatically. Minimum: `5` |

> The interval can be changed before starting a session. To apply a new interval, stop and restart monitoring.

---

## Privacy & Security

- **Your API key is never stored to disk.** It lives only in memory for the duration of the session.
- **Screenshots are never saved.** Each capture is encoded in memory, sent to the API, and immediately discarded.
- **All processing happens via Groq's API.** No local model inference is required.
- Review [Groq's privacy policy](https://groq.com/privacy-policy/) if you handle sensitive on-screen content.

---

## Models Used

| Model | Used For |
|---|---|
| `meta-llama/llama-4-scout-17b-16e-instruct` | Screen analysis and vision-aware chat replies |
| `llama-3.3-70b-versatile` | Text-only fallback when the vision model returns unusable output |

Both models are accessed through the Groq API. Model availability is subject to Groq's current offerings — update the model strings in the source if needed.

---

## Architecture Diagram

```
┌─────────────────────────────────────┐
│           tkinter UI (main thread)  │
│  ┌──────────────┐  ┌─────────────┐  │
│  │ Settings     │  │ Chat Display│  │
│  │ (API key,    │  │ (ScrolledText│  │
│  │  interval)   │  │  with tags) │  │
│  └──────────────┘  └─────────────┘  │
│         │                │          │
│    toggle_monitoring()   │          │
│         │         send_user_message()│
└─────────┼─────────────────┼─────────┘
          │                 │
          ▼                 ▼
┌─────────────────┐  ┌──────────────────┐
│ monitoring_loop │  │ get_text_response│
│ (daemon thread) │  │  (daemon thread) │
└────────┬────────┘  └────────┬─────────┘
         │                    │
         ▼                    ▼
   capture_screenshot()  capture_screenshot()
         │                    │  (silent context)
         ▼                    ▼
   analyze_screen()     Groq API call
         │               (vision or text)
         ▼                    │
    is_garbage()?  ◄──────────┘
         │
    add_message()
```

---

## Troubleshooting

**`ModuleNotFoundError: No module named 'groq'`**
```bash
pip install groq
```

**`ModuleNotFoundError: No module named 'PIL'`**
```bash
pip install Pillow
```

**`ImageGrab` not working on Linux**
`PIL.ImageGrab` may require `scrot` or `xclip` on some Linux desktop environments:
```bash
sudo apt-get install scrot
```

**API key errors at startup**
Ensure your key is copied exactly from [console.groq.com](https://console.groq.com) with no leading/trailing spaces.

**Rate limit warnings in chat**
Groq's free tier has per-minute token limits. Increase your screenshot interval to reduce API call frequency.

---

## Roadmap

- [ ] System tray integration (minimize to tray)
- [ ] Configurable AI persona / system prompt via settings panel
- [ ] Session transcript export (`.txt` / `.md`)
- [ ] Support for additional providers (OpenAI, Anthropic)
- [ ] Per-application context rules (e.g., silent during video playback)
- [ ] Hotkey to trigger an immediate analysis on demand

---

## Contributing

Contributions are welcome. Please open an issue before submitting a pull request for significant changes.

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Commit your changes: `git commit -m 'Add some feature'`
4. Push to the branch: `git push origin feature/your-feature-name`
5. Open a pull request

--- 

## Acknowledgements

- [Groq](https://groq.com) — for ultra-fast LLM inference
- [Meta / LLaMA](https://ai.meta.com/llama/) — for the underlying language models
- [Pillow](https://python-pillow.org) — for screenshot capture and image processing
