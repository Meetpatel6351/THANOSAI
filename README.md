# Thanos AI 🟣

A premium, voice-enabled desktop AI assistant built with **Python**, **CustomTkinter**, and **Gemini 2.x**. Designed to be resume-ready, recruiter-friendly, and production-quality.

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-macOS%20%7C%20Windows%20%7C%20Linux-lightgrey.svg)]()

</div>

## ✨ Highlights
- Three personalities: **Professional**, **Friendly**, **Thanos** (sarcastic MCU flair 😏)
- Voice assistant with wake word “Hey Thanos” (single-shot or hands-free)
- Smart intent routing for summarize, translate, code, email, explain, correct, search, reports, slides, steps, jokes, and more
- Gemini 2.x models with automatic fallback to the lite model if unavailable
- Polished CustomTkinter UI: status chips, quick actions, animated “Thanos is thinking…”, exportable chat history
- Lightweight web search via Wikipedia before hitting the model

## 📸 Screenshots
| Home | Voice Commands |
|------|-----------------|
| ![Thanos AI — Home](assets/screenshots/home.png) | ![Thanos AI — Voice](assets/screenshots/voice.png) |


## 🗂 Project Structure
```
assets/
  screenshots/
    home.png
    voice.png
ai_engine.py
voice_engine.py
thanos_ui.py
requirements.txt
README.md
.env.example
.gitignore
LICENSE
```

## 🚀 Installation

### Prerequisites
- Python 3.11+
- macOS, Windows, or Linux
- Internet access for Gemini and Wikipedia lookup

### Quick Setup
```bash
# Clone the repository
git clone https://github.com/Meetpatel6351/THANOSAI.git
cd THANOSAI

# Create and activate virtual environment
python3 -m venv .venv && source .venv/bin/activate

# Upgrade pip and install dependencies
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
```

### macOS Audio Setup
For microphone input on macOS, install PortAudio:
```bash
brew install portaudio
pip install pyaudio
```

## 🔧 Configuration

### Environment Variables
Create a `.env` file in the project root:
```bash
cp .env.example .env
```

Edit `.env` with your credentials:
```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
```

> ⚠️ **Security Note**: Never commit `.env` to version control. The file is already listed in `.gitignore`. Rotate API keys if they're ever accidentally exposed.

## ▶️ Quick Start

Run the application:
```bash
python3 thanos_ui.py
```

Once launched:
1. Select your preferred personality: **Professional**, **Friendly**, or **Thanos**
2. Say "Hey Thanos" to trigger voice mode or type your query
3. Use quick action buttons for common tasks (summarize, translate, code, etc.)
4. Export chat history via sidebar buttons or share to WhatsApp

## 📤 Export & Share
- Sidebar buttons let you export chat history to JSON for backups.
- Share the latest chat to WhatsApp directly (opens your browser with a prefilled message).

## 💡 Usage Examples

### Voice Commands
- "Hey Thanos, summarize this article: [paste URL or text]"
- "Translate to Spanish: Hello, how are you?"
- "Write Python code to scrape headlines"

### Text Mode
- Draft emails and documents
- Explain complex technical concepts
- Generate brainstorm ideas for presentations
- Switch personalities mid-conversation: "Switch to professional mode and create a report on renewable energy"

## 📚 Requirements

See `requirements.txt` for full dependency list:
- **customtkinter** — Modern GUI framework
- **google-generativeai** — Gemini API client
- **SpeechRecognition** — Voice input processing
- **pyaudio** — Audio capture (macOS requires PortAudio)
- **requests** — HTTP client for web search
- **python-dotenv** — Environment variable management
- **pillow** — Image handling
- **pygame** — Audio playback

**Minimum Requirements:**
- Python 3.11+
- Internet connection

## 🏗 Architecture

The project follows a clean, modular architecture:

| File | Purpose |
|------|---------|
| **ai_engine.py** | Personality-aware prompts, intent routing, Gemini 2.x client with fallback to lite model, Wikipedia search integration |
| **voice_engine.py** | Wake-word listening ("Hey Thanos"), noise handling, text-to-speech via macOS `say`, voice command parsing |
| **thanos_ui.py** | CustomTkinter UI with personality selector, status chips, chat bubbles, quick actions, voice controls, chat export |

### Data Flow
1. User input (text or voice) → Voice Engine (if voice)
2. Intent detection & personality injection → AI Engine
3. Gemini API call (with fallback) + optional Wikipedia search
4. Response formatting & UI display → Thanos UI
5. Export to JSON or WhatsApp sharing

## 🤝 Contributing

Contributions are welcome! Here's how to get started:

1. **Fork** the repository
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Make your changes** and test thoroughly
4. **Commit** with clear, conventional messages
5. **Push** to your fork and **open a Pull Request**

### Commit Message Guidelines
Follow conventional commits for clarity:
- `feat: add dark mode toggle` — New feature
- `fix: resolve voice timeout issue` — Bug fix
- `docs: update API key setup instructions` — Documentation
- `refactor: simplify intent routing logic` — Code cleanup
- `test: add unit tests for personality engine` — Test additions
- `chore: bump dependencies to latest` — Maintenance

### PR Guidelines
- Include a clear description of changes
- Add screenshots if UI was modified
- Reference any related issues
- Ensure code is well-commented

## 🔮 Roadmap

Future enhancements planned:
- [ ] Themed iconography and avatar selection
- [ ] Settings panel for hotkeys and prompt presets
- [ ] Offline STT/TTS backends for privacy
- [ ] Richer web search sources (news APIs, Reddit)
- [ ] Plugin system for custom integrations
- [ ] Multi-modal input (images, documents)
- [ ] Conversation memory and context management

## 📜 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for full details.

## 🙏 Acknowledgments

- **Google Gemini 2.x** for powerful LLM capabilities
- **CustomTkinter** for modern desktop UI
- **SpeechRecognition** library for voice processing
- Inspired by conversational AI assistants

---

<div align="center">

Made with ❤️ by [MEET PATEL]

[⬆ Back to top](#thanos-ai-)

</div>
