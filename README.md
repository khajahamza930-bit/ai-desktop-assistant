
# NXT — AI Desktop Assistant

<!-- Write your own short introduction to NXT. -->

## About

<!-- Explain why you built NXT and what problem it solves. -->

## Features

### AI Chat
<!-- Describe Groq integration, model configuration, and chat history. -->

### Quick Actions
<!-- Describe shortcut buttons and saved AI prompts. -->

### Application Commands
<!-- Explain supported English, Hindi, and Hinglish commands. -->

### Tasks and Reminders
<!-- Describe task creation, tracking, and reminders. -->

### File Manager
<!-- Describe browsing, searching, file operations, previews, and favorites. -->

### Settings
<!-- Describe the available application settings. -->

## Screenshots

<!-- Add screenshots using paths verified in your repository. -->

## Tech Stack

| Tool / Library | Purpose |
|---|---|
| Python | Main application |
| PySide6 | Desktop interface |
| Groq API | AI responses |
| SQLite | Local data storage |
| python-dotenv | Environment configuration |
| pytest | Testing |

<!-- Include other dependencies only after checking requirements.txt. -->

## Project Structure

```text
NXT/
├── app/
│   ├── core/
│   ├── services/
│   └── ui/
├── data/
├── models/
├── backups/
├── tests/
├── screenshots/
├── requirements.txt
├── main.py
├── .env
├── .gitignore
└── README.md
```

## Requirements

- Windows 10 or Windows 11 (verify compatibility)
- Python
- Git
- A Groq API key

## Installation

### 1. Clone the repository

```powershell
git clone <YOUR_REPOSITORY_URL>
cd <YOUR_PROJECT_FOLDER>
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

### 3. Activate the environment

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

## API Configuration

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-20b
```

Keep your API key private. Never commit `.env` to Git.

## Run the Application

```powershell
python main.py
```

## File Manager Shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl + C` | Copy |
| `Ctrl + X` | Cut |
| `Ctrl + V` | Paste |
| `Delete` | Delete |
| `F2` | Rename |
| `F5` | Refresh |
| `Alt + Up` | Go to parent folder |
| `Ctrl + A` | Select all |

## Running Tests

```powershell
python -m pytest -v
```

## Ideas and Next Steps

<!-- Write your own planned improvements. -->

## Project Status

<!-- Describe the current development status accurately. -->

## Author

**Khaja Ameen Uddin**

B.Tech — Computer Science and Engineering (Artificial Intelligence and Machine Learning)

GitHub: https://github.com/khajahamza930-bit

Project Repository: https://github.com/khajahamza930-bit/ai-desktop-assistant
