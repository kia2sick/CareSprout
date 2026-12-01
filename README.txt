CareSprout — patient appointment companion

TEAM
Add your name(s) before submitting the course project.

RUN FROM THE INNER CareSprout FOLDER (PowerShell)
1. If needed, install Python 3.11+ and create the environment:
   python -m venv .venv
2. Install the app dependencies:
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
3. Generate a secret in this terminal without putting it in the source:
   $env:CARESPROUT_SECRET_KEY = (& .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))")
4. Start the single-process Waitress server (debug is off):
   .\.venv\Scripts\python.exe run.py
5. Open http://127.0.0.1:5000 and register using fictional details.
   Stop the server with Ctrl+C.

The .venv has already been created and dependencies installed on this machine.
Python was found at:
C:\Users\Gaming PC\AppData\Local\Python\pythoncore-3.14-64\python.exe
If the python command is unavailable when recreating the environment, invoke
that executable with PowerShell's & operator, followed by -m venv .venv.

Do not use Live Server or open HTML directly for this version. Flask renders
the templates and handles saved data. The old browser-only version is preserved
in backups/pre-flask-2026-12-01/. Existing older backups remain intact.

Keep the same environment secret across server restarts if you want existing
sessions to remain valid. Generating a different secret logs everyone out but
does not delete accounts or records. No secret is included in the repository.
For HTTPS hosting, set CARESPROUT_HTTPS=1 to require secure cookies. This local
run binds to 127.0.0.1 and uses HTTP; leave that flag unset for local testing.

WHAT WORKS
- Public landing page and informational care-team page.
- Registration, hashed passwords, login, logout, expiring signed-cookie sessions.
- Protected patient dashboard showing only the signed-in user's information.
- Record/view/edit/delete appointments; mark cancelled or restore a tracker mark.
  These are records of visits patients arrange themselves, not clinic bookings.
- Visit-specific preparation tasks: add, mark complete/unfinished, remove.
- Saved personal takeaways and follow-up text, separately for each visit.
- General personal question list: add, edit, mark answered/unanswered, delete.
- Browser filters for upcoming/past/cancelled visits and unfinished tasks.
- Accessible help toggle, HTML validation, JS feedback, and server error messages.
- Core forms work even when JavaScript is disabled.

ORGANIZATION
app.py                 Flask factory, routes, session/CSRF checks, ownership,
                       input validation, redirects, and simple error pages.
storage.py             JSON read/structure checks, lock, and atomic file writes.
run.py                 Single-process Waitress entry point, debug disabled.
templates/base.html    Shared head, navigation, feedback, footer, CSS/JS links.
templates/forms.html   Reusable hidden CSRF input macro.
templates/index.html   Public landing page, preserving the original design.
templates/account.html Login and registration forms.
templates/patient.html Patient dashboard, appointment cards, general questions.
templates/appointment_form.html  Add/edit appointment details.
templates/appointment.html       Visit-specific tasks, notes, and record actions.
templates/team.html    Care-team future-feature explanation; no patient access.
templates/error.html   Friendly 400/404/405/413/500/503 pages.
static/styles.css      Existing cream/sage styling and responsive layouts.
static/app.js          Small progressive enhancements; it does not save data.
instance/data.json     Created on first successful registration; ignored by Git.
tests/test_app.py      Standard-library unittest backend checks, temporary JSON.
tests/browser_check.py Optional Playwright checks using installed Google Chrome.
requirements.txt       Flask and Waitress versions.
requirements-test.txt  Optional browser-test dependency.
DEFENSE.txt            Plain-language explanation and suggested demo sequence.

JSON DATA MODEL
The one JSON object contains users, appointments, and questions arrays.
User: id, name, email, password_hash. Plaintext passwords are not written.
Appointment: id, user_id, doctor, date, time, location, cancelled, tasks,
             notes, follow_up.
Task (inside an appointment): id, text, done.
Question: id, user_id, text, answered.
Record IDs are UUID strings. Ownership comes from the authenticated session,
never from a submitted user_id. Tasks inherit their appointment's ownership.

VALIDATION AND REQUESTS
GET displays pages or edit forms. POST performs changes. Successful POSTs
redirect to a GET page so refresh does not repeat the write. Invalid forms
render their inputs and an error (password fields are never repopulated).
All form submissions carry a session-bound CSRF token. The server checks it,
then validates input and ownership before saving. Date/time checks reject
impossible dates and malformed times. A 64 KiB limit rejects oversized requests.
Jinja escapes displayed text; JavaScript uses textContent for feedback.

The data lock covers read through write for requests inside one server process.
A temporary file is written and atomically replaces the old JSON only after a
successful write. Corrupt/unreadable files produce a 503 instead of resetting
records. Keep data backups outside source control. Do not run multiple server
processes against this file: the in-process lock cannot coordinate them.

TESTING
Backend (15 tests; passed):
  .\.venv\Scripts\python.exe -m unittest discover -s tests -v
Tests cover accounts/hashes/login/logout, restart reads, appointment CRUD/status,
tasks/notes/questions, invalid/missing data, malformed CSRF tokens, large forms,
HTML escaping, corrupt storage, and a second account denied every private route.

Optional browser checks (passed in installed Chrome):
  .\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
  .\.venv\Scripts\python.exe tests/browser_check.py
Checks cover registration and JS password feedback/focus, help show/hide,
appointment creation, task completion/filtering, literal typed HTML, notes after
reload, question editing/answered status, date filters, cancellation marks,
logout, and no-JavaScript login. Landing/account/dashboard/detail pages were
checked for overflow at 320px, 375px, and 1366px. No JS page errors were recorded.
Dashboard screenshots are saved under ignored test_artifacts/ and were reviewed.
These tests use temporary data and never modify your actual instance/data.json.
No physical-phone, screen-reader, HTTPS deployment, or load test was performed.

REMAINING SCOPE
Care-team accounts, doctor access, messaging, reminders, password reset, email
verification, and login throttling are not implemented. The care-team page
contains no patient records. Any future doctor access must require an approved
role and association with that patient's appointment on every request.
Questions remain a general patient list; follow-up tasks remain plain text.
The default date grouping uses Toronto when timezone data is installed, otherwise
the server's local date. It groups by calendar date, not clinic timezone or time.
This is a local course app, not a service for real patient information.

COURSE REQUIREMENTS
The original CourseProject2026.pdf is no longer at its earlier supplied path.
Implementation used its requirements already extracted in this conversation:
public page; accounts with hashed passwords; authenticated CRUD dashboard;
per-user isolation; meaningful DOM features; server validation; JSON/file
persistence; and sessions/JWT. SQL and frameworks on the front end were avoided.
The report, AI collaboration log, team information, Git checkpoints, and final
release still need your review/preparation. No commit or push was performed.

REFERENCES USED FOR IMPLEMENTATION
https://flask.palletsprojects.com/en/stable/tutorial/views/
https://flask.palletsprojects.com/en/stable/web-security/
https://flask.palletsprojects.com/en/stable/config/
https://werkzeug.palletsprojects.com/en/stable/utils/
