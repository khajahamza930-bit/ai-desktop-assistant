# NXT — AI Desktop Assistant



A Windows based desktop application which uses Python, PySide6 and Groq to provide an integrated solution comprising AI, application execution, task and note functionality and file handling – all within one application.



## About



NXT is a personal project which aims to integrate various desktop tools and AI functionality into a single application.



It allows users to interact with an AI, manage tasks and start applications (those that are supported), as well as handle files and folders.



## Features



AI Chat

Chat with AI (via Groq API).

Define which AI is used.



Save chat history to local device (SQLite).

Access past chats.

Quick Actions

Define personalised buttons.

Start supported applications via defined buttons.

Save commonly used AI prompts.

Add, edit and delete buttons.



Application Commands

Start supported applications using text-based commands.

Understand both English and Hindi (and Hinglish) text commands.

Applications that can be started include: Notepad, Calculator, File Explorer and Visual Studio Code.

Tasks & Notes

Define tasks.

Define dates/times for notes/reminders.

Receive alerts (either via Windows or via a message within the application) when notes/reminders are due.

File Manager

Access computers drives, folders and directories.

Search for files.

Create new folders.

Copy, move, rename and delete files.

View contents of supported text files.

Access details relating to files.

Define favourite folders and access recent folders.

System Information

See details regarding:

CPU

Memory

Battery

NVIDIA graphics card (where supported)

Settings & Credentials

Define settings.

Store credentials (for accessing APIs) securely in Windows credential store.

Technology



Python – primary language



PySide6 – for building the application GUI

Groq API – to enable AI chat



SQLite – for storing application data locally

python-dotenv – to define environment variables

keyring – to securely store credentials



Project

```text

AI-Desktop-Assistant/

│

├── app/

│ ├── core/

│ ├── services/

│ └── ui/

│

├── data/

├── tests/

├── main.py

├── requirements.txt

├── .gitignore

└── README.md

```

Requirements

Prior to starting NXT ensure that you have:

Windows 10 or newer.

Python version 3.13.

Git.

Internet access (to allow access to the Groq API).

## Installation

Clone the code-base

```powershell

git clone https://github.com/khajahamza930-bit/ai-desktop-assistant.git

cd ai-desktop-assistant

```

Set up a virtual environment

```powershell

py -3.13 -m venv .venv

```

Activate virtual environment

```powershell

Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned

.\.venv\Scripts\Activate.ps1

```

Install packages

```powershell

python -m pip install --upgrade pip

pip install -r requirements.txt

```

Groq API

As mentioned above, NXT uses the Groq API to provide AI chat functionality.

Follow these steps to set up your Groq API key:

1. Generate a Groq API key (via the Groq developer site).

2. Start NXT and use the application’s facilities to enter your Groq API key (these facilities support setting-up credentials).

3. Choose which AI to use (from those configured).

4. Ensure that your machine is connected to the Internet when using the AI chat facility.

By default, the following AI will be set up:

```text

openai/gpt-oss-20b

```

Never disclose your Groq API key. Avoid uploading it to GitHub and never publish it.

Execute Application

Once dependencies are installed and your Groq API key has been set up, start NXT by executing:

```powershell

python main.py

```

Execute Tests

Automated testing has been implemented to test both the application and features provided by NXT.

To execute the tests use:

```powershell

python -m pytest -q tests

```

Data

As noted above, NXT stores application related information (including chat, tasks and buttons) locally using SQLite.

Local files (both the SQLite database and environmental setup information) are not included in Git (they are ignored via .gitignore).

Improvements

Further enhancements may be made to this project including:

Increasing the range of supported commands to control applications.

Enhancing the AI functionality.

Introducing further desktop automation functionality.

Enhancing the application’s interface and improving the user experience.

Further developing automated testing.

Project



NXT is a personal project which is currently under active development. As such, additional features and/or functionality may be introduced in future.



Khaja Ameen Uddin



B.Tech – Computer Science and Engineering (Artificial Intelligence and Machine Learning)
