CareSprout — SOEN 287 front-end foundation

RUN
Open index.html in a browser, or use VS Code Live Server. No installation,
framework, build command, server, or external asset is required.

Team members: add your name(s) before submission.
Stack: semantic HTML, responsive CSS, plain JavaScript.

FILES AND PAGE STRUCTURE
index.html      Public landing page: introduction, who we are, three features,
                patient and care-team introductions.
account.html    Demo login and registration forms; public dashboard links.
patient.html    Appointments, booking preview, preparation checklist, inbox draft.
team.html       Day calendar, preparation note draft, inbox reply draft.
styles.css      Shared colors, spacing, forms, cards, Grid/Flexbox and breakpoints.
script.js       Shared demo interactions. Loaded with defer after HTML parsing.
checks/browser-check.html  Optional browser verification page (see below).
backups/original-skeleton-2026-11-15/  Original index.html, script.js, README.txt.

The original README is in the backup. Git configuration and .DS_Store were
left intact. No commit or push was performed.

JAVASCRIPT, IN PLAIN LANGUAGE
1. The doctors object holds fictional names, available dates and time arrays.
   Changing doctor rebuilds the date options. Changing date rebuilds times.
   Submitting displays the selected details and says no booking occurred.
2. Checklist change events count checked boxes and update the progress bar.
   Reset clears both the boxes and progress.
3. The draft-form handler reads a textarea, rejects whitespace-only text,
   and displays a preview using textContent (typed HTML stays literal text).
   Preparation previews also identify the selected patient/appointment.
4. Login shows demo feedback. Registration checks matching dummy passwords
   and a nonblank name. HTML required/type/minlength handles basic checks.
   Dummy passwords are cleared after successful demo checks.
5. Each page-specific handler starts by checking whether its form exists.
   This lets three pages share one small script without missing-element errors.

CURRENT LIMITS
Everything is fictional and public. No real authentication, account creation,
booking, message delivery, publishing, authorization, storage, or cross-page
synchronization exists. Reloading clears interactive changes; browser form
restoration can vary. Draft previews can be edited by changing the form text
and previewing again. Use dummy data only.
The fixed calendar is a day-view foundation, not an interactive month calendar.
The patient and care-team examples are independent; neither updates the other.
There is no claim that medical or patient data is secured in this prototype.

VERIFICATION
Passed local static checks on all four pages: local file links, cross-page and
same-page anchors, label/input connections, and unique HTML IDs. Reviewed
responsive CSS with one-column cards/header wrapping below 620px and a scroll
container for the schedule table. Checked the original backup files exist.

Attempted headless Chrome, including an approved retry outside the sandbox.
The sandbox attempt failed with GPU process errors; retries produced no usable
DOM output. Browser interactions and rendered desktop/phone appearance therefore
could not be verified in this environment. No claim is made that browser checks
passed. No external HTML validator, screen reader, or physical phone was used.

To check locally, use Live Server and open checks/browser-check.html. It loads
all four pages in 375px and 1280px frames and reports PASS/FAIL for overflow,
main content, dependent booking selections, preview disclaimers, checklist
count/reset, whitespace drafts, literal HTML text rendering, email validation,
password mismatch, and demo account feedback. This helper uses async functions
only for testing page loads; the application script uses basic course topics.
File:// browser restrictions may prevent the helper reading its frames; use
Live Server if that happens. Also manually follow navigation, resize the pages,
tab through forms, test empty submissions, and reload to confirm transient data.

COURSE REQUIREMENTS AND NEXT BUILD STEP
Read CourseProject2026.pdf before implementation. This front-end step does not
fulfil the full final rubric. The PDF's Week 9 milestone also asks for an
authentication skeleton; the account UI here is explicitly a demo, not working
authentication. Do not present it as meeting that requirement yet.

Next: choose Node.js or Flask and add server-side registration/login with
hashed passwords, server validation, sessions or JWT, and JSON/file storage.
Plan records with user IDs, approved doctor roles, appointments linking patient
and doctor IDs, preparation instructions linked to appointment IDs, and message
threads linked to appointment IDs. On every server request, allow a patient
only their records, and a doctor only information associated with appointments
assigned to that doctor. Never trust a role or record ID supplied by a browser.

Then add appointment create/read/update/delete, server-checked availability and
double-booking prevention, date/time handling, preparation persistence, and
appointment-scoped conversations. The live checklist is today's dynamic DOM
foundation. All final form submissions need independent server validation.

Before course submission: complete team information, maintain meaningful Git
history yourself, record 3–5 AI collaboration examples and your judgments,
write the required report, and prepare the oral defense and final release.
The PDF is a source of course requirements, not permission to commit or publish.
