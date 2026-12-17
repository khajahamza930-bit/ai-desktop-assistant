# NXT – AI Desktop Assistant



A Windows based application (developed using Python and PySide6) which provides access to AI chat along with various desktop functions.



## Features



AI Chat – Chat with AI (via the Groq API) and store chat messages on your computer.

Quick Actions – Define shortcuts for commonly used commands and/or chat prompts.

Application Control – Use English, Hindi and/or Hinglish to control compatible applications.

Task/Reminder – Define tasks and set reminders. Notifications can then be sent.

File Operations – View and manipulate files (copy, move, rename and remove).

System Details – See details relating to your computers CPU, RAM, batteries and recognised NVIDIA graphics cards.

Application Options – Access and define options for NXT. Store Groq API keys securely.



Technologies



Python 3.13

PySide6

Groq API

SQLite

python-dotenv

keyring



## Requirements



Windows 10 (or later)

Python 3.13

Git

Access to the internet (for AI chat)



## Installation

Clone this project from source control.



```powershell

git clone https://github.com/khajahamza930-bit/ai-desktop-assistant.git

cd ai-desktop-assistant

```



Set-up a virtual environment (and activate it):



```powershell

py -3.13 -m venv .venv

.\.venv\Scripts\Activate.ps1

```



Install libraries:



```powershell

python -m pip install --upgrade pip

pip install -r requirements.txt

```



Setting up Groq API



1. Obtain a Groq API key (from their web site).

2. Enter this into the ‘credentials’ section within NXT.

3. Choose an AI model (from those provided).



Default AI model:



```text

openai/gpt-oss-20b

```



Never share your Groq API key.

Running NXT



```powershell

python main.py

```



Running tests



```powershell

python -m pytest -q tests

```



Saving Data



Local storage is used to store data relating to NXT. Groq API keys are stored securely within Windows. Neither local data nor files defining the environments are added to source control.

Upcoming Enhancements

Further application control options.



Enhanced AI capabilities.

Additional desktop controls.

Enhance and further test NXT.



Declaration of AI use



During development, ChatGPT was used to help with coding, problem solving and to obtain recommendations for developing this project. AI generated recommendations and code were analysed, altered and tested as part of developing this project. Both self-directed and AI supported development was undertaken to produce this project.



Khaja Ameen Uddin



B.Tech – Computer Science and Engineering (specialising in Artificial Intelligence and Machine Learning)
