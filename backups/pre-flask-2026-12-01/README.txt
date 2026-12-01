CareSprout — patient-first front-end skeleton

RUN
Open index.html in a browser or use VS Code Live Server. No dependencies or build
step. Use fictional data only. All data changes disappear on reload.

FILES
index.html      Public landing page.
patient.html    Appointment tracker, preparation, questions, notes, optional inbox.
patient.js      Patient tracker, visit-specific tasks/notes, and filters.
script.js       Existing personal question list, account checks, and draft previews.
styles.css      Shared appearance, responsive layouts, and forms.
account.html    Demo login and registration; no actual accounts or login.
team.html       Smaller supporting care-team demonstration; not synchronized.
backups/        Historical copies, including an old browser check helper.

PATIENT FEATURES
1. Appointment tracker: add details for visits already booked with a clinic.
   View, edit, mark cancelled, or undo the cancellation mark. The tracker never
   books, reschedules, or cancels a real clinic appointment. Dates can be past
   or future (2000–2100); time is recorded in the clinic's local time.
2. Preparation: choose a recorded visit, add tasks, mark complete, and remove.
   Each visit has its own task array. These are patient-entered reminders or
   clinic instructions the patient copies, not generated medical guidance.
3. Questions: the existing general list supports add/edit/remove/answered status.
   It is independent of the appointment selector for now and is never sent.
4. Personal notes: choose a visit, write takeaways and follow-up text, then use
   Keep notes on this page. You can update or clear both fields and submit again.
   Submit before switching visits or updating tracker records to keep edits in
   memory. Follow-up tasks are plain text; no reminders or clinical records.
5. Filters: all/upcoming/past/marked-cancelled visits; all/unfinished tasks.
   Date filters use the device's current calendar date, not a UTC timestamp.
   Today's appointments count as upcoming regardless of their time.

HOW PATIENT.JS WORKS
appointments is a plain array of objects. Each object has doctor, date, time,
location, cancelled, tasks, notes, and followUp values. Two fictional records
show the structure. editingAppointment = -1 means adding; otherwise it holds
an array index. The selected-visit dropdown also holds an appointment index.
There is no permanent ID system yet because tracker entries are not deleted.

showAppointments displays entries matching the filter. showVisitOptions builds
the selected-visit dropdown. showTasks builds checkboxes for that visit only.
showSelectedVisit loads the selected visit's tasks and notes. showNotePreviews
shows the submitted notes. Small addText/addButton helpers avoid repeating DOM
creation. Text uses textContent so typed HTML is shown literally.

Events remain basic: submit + preventDefault for forms, click for buttons,
change for dropdowns/checkboxes, and the earlier focus/keyboard events for
questions. HTML required/type/minlength/maxlength/pattern does native validation.
JavaScript checks whitespace, lengths, and password matching, with error focus.
Names allow accents and punctuation. Simple regexes normalize name whitespace
and check that dummy passwords aren't all spaces; passwords are never trimmed.
HTML type=email checks format, not ownership or whether an address exists.

CURRENT LIMITS / NEXT STEPS
No backend, authentication, authorization, persistence, real booking, medical
advice, message delivery, notifications, or synchronization exists. All pages
are public demos. Drafts and tracker records exist only in this browser page.
Date filtering is a simple calendar-date comparison, not timezone-aware booking.
The doctor page and optional inbox are supporting placeholders, not prerequisites
for patients to use their tracker. Account feedback explicitly says it is a demo.

Next: add server-side accounts, hashed passwords, sessions, and file/JSON storage.
Validate every request independently on the server and check record ownership.
Then link questions to visits if desired. Browser validation is not security.
This skeleton does not satisfy the complete final course rubric yet.

VERIFICATION
Static checks: local links/anchors, unique IDs, labels/descriptions, JS element
references, and patient.js loading with defer. Browser execution and rendered
phone appearance have not been verified in this environment. Existing responsive
styles stack the card columns at phone widths. The historical browser helper in
backups targets the old booking/checklist UI and is no longer a current test.

MANUAL REVIEW CHECKLIST
- Add a fictional appointment; edit it and cancel an edit. Try empty/space-only
  doctor/location and missing dates/times. Errors should not add tracker entries.
- Mark a visit cancelled, filter cancelled entries, and undo the mark. This is
  clearly a local mark; upcoming/past exclude cancelled entries.
- Try upcoming/past/all filters. Dates are compared with today on your device;
  the fixed sample dates may both become past later.
- Select each visit; add/check/remove tasks. Other visits must remain unchanged.
  Switch to unfinished; checked tasks disappear and the total stays correct.
- Submit notes for one visit; switch away and back. Submitted notes stay in that
  visit until reload. Empty submitted notes clear previews. Other visits differ.
- Add/edit/mark answered/remove questions; Enter submits and Escape cancels edits.
- Type <b>example</b> in tasks, questions, or notes: it should remain literal text.
- Tab through controls and resize to phone width; confirm text wraps and buttons
  are reachable. Reload to restore samples and clear your additions.
- Check account validation and optional message previews on their existing pages.

The original backup remains in backups/original-skeleton-2026-11-15/.
This work has not been committed or pushed.

DASHBOARD GUIDANCE AND ACTION NOTICES
The How do I use this space? button toggles the is-hidden CSS class on a short
help panel. display:none removes the closed panel from layout and accessibility
navigation. aria-expanded tells assistive technology whether it is open.

Successful tracker, preparation-task, and note submissions call showActionNotice.
It updates textContent, adds is-visible, and uses setTimeout to hide the notice
after five seconds. clearTimeout restarts the wait if another action occurs.
CSS fixed positioning and z-index keep it visible above page content, while
pointer-events:none lets clicks pass through. The persistent form feedback still
contains the result after the temporary notice fades away.

The notice uses opacity and transform transitions for a small fade/slide.
Reduced-motion preferences disable movement. No interval, mouse-coordinate
tracking, or animation loop is needed for these features.

Manual checks: open/close guidance by mouse and Enter/Space; check button text
and aria-expanded. Submit each of the three forms and confirm the notice appears
for five seconds. Submit twice quickly: the newest notice gets its full timeout.
Invalid forms must not show a success notice. Check a phone-sized window and
reduced-motion mode. These browser checks have not yet been run here.
