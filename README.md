# NXT - AI Desktop Assistant

NXT is a Windows desktop app i made with Python and PySide6. It combines AI chat with a bunch of useful everyday desktop tools.

## What it does

- **AI Chat:** Chat using the Groq API and save your chat history locally.
- **Quick Actions:** Set up shortcuts for commands and prompts you use a lot.
- **App Control:** Control supported apps using English, Hindi, or Hinglish.
- **Tasks & Reminders:** Create tasks, set reminders, and get notifications.
- **File Operations:** Browse, copy, move, rename, and delete files.
- **System Details:** Check CPU, RAM, battery, and NVIDIA GPU info.
- **Settings:** Tweak app options and store your Groq API key securely.

## Tech used

- Python 3.13
- PySide6
- Groq API (default model: `openai/gpt-oss-20b`)
- SQLite
- python-dotenv
- keyring

## Requirements

- Windows 10 or later
- Python 3.13 and Git
- Internet connection (for AI chat)

## How to run

```powershell
git clone https://github.com/khajahamza930-bit/ai-desktop-assistant.git
cd ai-desktop-assistant
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

**Groq API setup:**
Get a key from Groq's website, paste it into the credentials section inside NXT, and pick a model. Don't share your key with anyone.

**Tests:**
```powershell
python -m pytest -q tests
```

## Notes

- Your data is stored locally and your Groq API key is saved securely in Windows using `keyring`.
- ChatGPT was used during development to help with coding, debugging, and ideas. All code was reviewed, changed where needed, and tested by me.
