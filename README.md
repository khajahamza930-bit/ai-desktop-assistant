
<div align="center">

# NXT — AI Desktop Assistant

### Your Desktop. Your Commands. Your AI.

A personal AI-powered Windows desktop assistant built with Python, PySide6 and Groq. Bringing AI conversations, desktop automation, task management and file operations together in one modern interface.

![Python](https://img.shields.io/badge/Python-3.x-blue?style=for-the-badge&logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/GUI-PySide6-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![Groq](https://img.shields.io/badge/AI-Groq-orange?style=for-the-badge)
![Windows](https://img.shields.io/badge/Platform-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)

</div>

---

## About NXT

NXT is a personal AI desktop assistant designed to make everyday computer interactions easier and more efficient.

Built using Python and PySide6, NXT combines AI-powered conversations with practical desktop utilities in a single application.

Users can interact with an AI assistant, launch supported applications, manage tasks, organize files and create custom shortcuts through a modern graphical interface.

NXT is an evolving development project focused on bringing useful AI capabilities and desktop productivity together.

## Features

### 1. AI Chat
- AI-powered conversations using the Groq API.
- Configurable AI model.
- Persistent conversation storage using SQLite.
- Conversation history accessible through the sidebar.

### 2. Quick Actions
- Create custom shortcut buttons.
- Launch supported desktop applications.
- Execute predefined AI prompts.
- Quickly access frequently used actions.

### 3. Application Commands
- Launch supported applications using natural language.
- Understand English and Hindi/Hinglish command phrases.
- Supports applications such as Notepad, Calculator, File Explorer and Visual Studio Code.

### 4. Task Management
- Create and manage tasks.
- Organize daily activities.
- Work with task reminders.

### 5. File Manager
- Browse files, folders and available drives.
- Navigate between directories.
- Search for files.
- Create folders.
- Copy, cut and paste files.
- Rename and move files.
- Delete files and folders.
- Preview supported text files.
- View file properties and metadata.
- Save favorite folders.
- Access recently visited folders.

### 6. Settings
- Configure application settings.
- Manage assistant configuration.

---


## Screenshots

### 01. Main Window
![NXT Main Window](01-main-window.png)

### 02. Quick Actions
![NXT Quick Actions](02-quick-actions.png)

### 03. File Manager
![NXT File Manager](03-file-manager.png)

### 04. Task Reminder
![NXT Task Reminder](04-task-reminder.png)

### 05. NXT Chat
![NXT Chat](05-nxtchat.png)

### 06. NXT Interface
![NXT Interface](06-nxt-interface-extra.png)

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| PySide6 | Desktop graphical interface |
| Groq API | AI-powered conversations |
| SQLite | Local data persistence |
| python-dotenv | Environment configuration |
| Vosk | Speech recognition dependency |
| sounddevice | Audio input dependency |
| pyttsx3 | Text-to-speech dependency |
| NumPy | Numerical operations |
| pytest | Automated testing |

---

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
│   └── jarvis.db
│
├── models/
├── backups/
├── tests/
├── screenshots/
│
├── requirements.txt
├── main.py
├── .env
├── .gitignore
└── README.md
```

*This is a simplified project structure. The existing database filename `jarvis.db` is intentionally retained for compatibility with existing application data.*

---

## Installation

### Prerequisites

- Windows 10 or Windows 11.
- Python installed.
- Git installed.
- A Groq API key for AI functionality.

### Step 1. Clone the repository

```bash
git clone --branch wip/quick-actions-checkpoint-20261203 https://github.com/khajahamza930-bit/ai-desktop-assistant.git
```

### Step 2. Navigate to the project directory

```bash
cd ai-desktop-assistant
```

### Step 3. Create a virtual environment

```bash
python -m venv .venv
```

### Step 4. Activate the virtual environment

For Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 5. Install dependencies

```bash
python -m pip install -r requirements.txt
```

---

## API Configuration

NXT uses the Groq API to provide AI-powered conversations.

### Configure your API key

1. Obtain an API key from the Groq developer platform.
2. Create a `.env` file in the project root.
3. Add the following configuration:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-20b
```

Replace the placeholder with your actual API key.

**Important:** Never upload your `.env` file or expose your API key publicly.

---

## Running the Application

After completing the installation and configuration, start NXT using:

```bash
python main.py
```

---

## File Manager Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl + C` | Copy selected items |
| `Ctrl + X` | Cut selected items |
| `Ctrl + V` | Paste items |
| `Delete` | Delete selected items |
| `F2` | Rename selected item |
| `F5` | Refresh directory |
| `Alt + Up` | Navigate to parent directory |
| `Ctrl + A` | Select all items |

---

## Running Tests

NXT includes automated tests for application services.

Run the test suite using:

```bash
python -m pytest -v
```

---

## Development Roadmap

NXT is continuously evolving. Future improvements may include:

- Expanding AI assistant capabilities.
- Adding more desktop automation features.
- Improving natural-language command handling.
- Enhancing the user interface.
- Expanding custom Quick Actions.
- Improving application reliability and performance.

---

## Project Status

**Actively Developed**

NXT is a personal software development project. Features and implementation details may evolve as development continues.

---

## Author

**Khaja Ameen Uddin**

B.Tech — Computer Science and Engineering  
Artificial Intelligence and Machine Learning

GitHub: [@khajahamza930-bit](https://github.com/khajahamza930-bit)

Project Repository: [NXT AI Desktop Assistant](https://github.com/khajahamza930-bit/ai-desktop-assistant)

---

<div align="center">

### NXT — Your Desktop, Powered by Intelligence.

*Built with Python, creativity and a passion for Artificial Intelligence.*

</div>
