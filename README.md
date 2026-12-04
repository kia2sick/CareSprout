# CareSprout https://kiaarchived.pythonanywhere.com/

CareSprout helps patients organize appointments and prepare for visits for themselves or a family member.
 
**Stack:** Python, Flask, Waitress, HTML, CSS, JavaScript, and JSON.

## Features

- Patient accounts, family care profiles, and a dashboard for upcoming and past visits.
- A clinic map and booking calendar with fictional locations, providers, and availability.
- Editable preparation checklists, appointment questions, notes, and follow-up tasks.
- A separate provider sign-in for assigned visits, preparation instructions, and replies.

## Run locally on Windows

Open PowerShell in the CareSprout folder containing `app.py`. With Python 3.11 or newer installed, run these setup commands once:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

In the same terminal, set the session key and start the server:

```powershell
if (-not $env:CARESPROUT_SECRET_KEY) {
    $env:CARESPROUT_SECRET_KEY = (& .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))")
}
.\.venv\Scripts\python.exe run.py
```

Open [http://127.0.0.1:5002](http://127.0.0.1:5002) and create a patient account under **Care Space**. Press **Ctrl+C** in the terminal to stop the server.


