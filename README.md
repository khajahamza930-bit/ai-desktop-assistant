
# NXT — AI Desktop Assistant

A Windows desktop assistant built with Python, PySide6, and Groq. It combines AI conversations, application commands, task reminders, file management, and system monitoring in one desktop application.

## About

NXT is a personal desktop assistant project developed to bring useful desktop tools and AI-powered features together in one application.

The application provides a graphical interface for interacting with an AI assistant, managing tasks, launching supported applications, and working with files and folders.

## Features

### AI Chat
- Chat with an AI model through the Groq API.
- Configure the AI model used by the application.
- Store conversations locally using SQLite.
- Browse previous conversations from the chat history.

### Quick Actions
- Create custom shortcut buttons.
- Launch supported applications using shortcuts.
- Save AI prompts for frequently used tasks.
- Add, update, and remove shortcuts.

### Application Commands
- Launch supported desktop applications using text commands.
- Understand supported English and Hindi/Hinglish commands.
- Open applications such as Notepad, Calculator, File Explorer, and Visual Studio Code.

### Tasks and Reminders
- Create and manage tasks.
- Set reminder dates and times.
- Receive notifications for due reminders through Windows notifications or an application message fallback.

### File Manager
- Browse drives, folders, and directories.
- Search for files.
- Create folders.
- Copy, move, rename, and delete files.
- Preview supported text files.
- View file information.
- Manage favorite folders and recently visited locations.

### System Dashboard
- View CPU usage.
- Monitor memory usage.
- View battery information.
- Display NVIDIA GPU information when supported monitoring information is available.

### Settings and Security
- Manage application preferences.
- Store API credentials using Windows credential storage.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| PySide6 | Desktop graphical interface |
| Groq API | AI-powered conversations |
| SQLite | Local application data storage |
| python-dotenv | Environment configuration |
| keyring | Secure credential storage |

## Project Structure

```text
AI-Desktop-Assistant/
│
├── app/
│   ├── core/
│   ├── services/
│   └── ui/
│
├── data/
├── tests/
├── main.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Requirements

Before running NXT, make sure you have:

- Windows 10 or later.
- Python 3.13.
- Git.
- An internet connection for Groq API access.

## Installation

### 1. Clone the repository

```powershell
git clone https://github.com/khajahamza930-bit/ai-desktop-assistant.git
cd ai-desktop-assistant
```

### 2. Create a virtual environment

```powershell
py -3.13 -m venv .venv
```

### 3. Activate the environment

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Groq API Configuration

NXT uses the Groq API to generate AI responses.

1. Create an API key through the Groq developer platform.
2. Open NXT and configure your API key through the application's supported credential settings.
3. Select the configured AI model.
4. Make sure your computer has an internet connection when using AI chat.

The default configured model is:

```text
openai/gpt-oss-20b
```

Keep your API key private. Do not upload it to GitHub or share it publicly.

## Running the Application

After installing the dependencies and configuring your API credentials, run:

```powershell
python main.py
```

## Running Tests

The project includes automated tests for its application services and functionality.

Run the test suite with:

```powershell
python -m pytest -q tests
```

## Data Storage

NXT uses SQLite for local application data, including conversations, tasks, and shortcuts.

The database is stored locally under the `data` directory. Local database files and environment configuration are excluded from Git through `.gitignore`.

## Future Improvements

This project is still being developed. Possible areas for improvement include:

- Expanding application command support.
- Improving the AI assistant's capabilities.
- Adding more desktop automation features.
- Improving the user interface and user experience.
- Expanding automated test coverage.

## Project Status

NXT is an actively developed personal project. Features and functionality may change as development continues.

## Author

**Khaja Ameen Uddin**

B.Tech — Computer Science and Engineering (Artificial Intelligence and Machine Learning)
