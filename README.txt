CareSprout — Grow with care.

RUN
Open index.html in a browser, or use VS Code Live Server.
No installation, framework, or build command is required.

FILES
index.html      Landing page and links to care spaces.
account.html    Login and registration forms.
patient.html    Appointment selections, preparation checklist, and message drafts.
team.html       Day schedule, preparation notes, and reply drafts.
styles.css      Shared appearance and responsive layouts.
script.js       Shared form interactions, loaded with defer.
backups/browser-check.html  Browser verification helper; open with Live Server.
backups/        Earlier source snapshots, kept as historical copies.

WORK IN PROGRESS
The current implementation runs in the browser. Forms validate input and show
selected appointment details or draft text. The checklist updates immediately.
Server-side authentication, account creation, appointment booking, message
delivery, storage, access controls, and cross-page synchronization are not
implemented. Reloading clears interactive changes; browser form restoration
can vary. The day schedule is static. This is not yet a deployed care service.

CHECKING THE SITE
Use Live Server to open backups/browser-check.html for layout and interaction
checks. Also follow navigation, resize the pages, and test forms by keyboard.
The check page must actually be run before claiming its checks passed.

NEXT DEVELOPMENT STEP
Add server-side accounts, validation, access controls, persistent appointments,
and messaging. Product wording on the pages does not implement these features.
