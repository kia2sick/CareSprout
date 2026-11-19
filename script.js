// Loaded with defer by account.html, patient.html, and team.html.
// index.html has no JavaScript. Changes stay on the current page; no server or storage.

// ==================================================
// PATIENT.HTML — appointment choices and checklist
// ==================================================
// patient.html: doctor data for the Choose an appointment form.
const doctors = {
  duroseau: {
    name: "Dr. Patricia Duroseau",
    dates: [
      { label: "November 20, 2026", times: ["10:00 a.m.", "2:00 p.m."] },
      { label: "November 23, 2026", times: ["9:00 a.m.", "11:00 a.m."] }
    ]
  },
  rivera: {
    name: "Dr. Sam Rivera",
    dates: [
      { label: "November 24, 2026", times: ["9:30 a.m.", "1:30 p.m."] },
      { label: "November 26, 2026", times: ["10:30 a.m.", "3:00 p.m."] }
    ]
  }
};
// patient.html: appointment dropdowns and selected-appointment feedback.
// Skip this section on pages without the booking form.
const bookingForm = document.getElementById("booking-form");
if (bookingForm) {
  // Keep references to the dropdowns and the feedback paragraph.
  const doctorSelect = document.getElementById("doctor");
  const dateSelect = document.getElementById("visit-date");
  const timeSelect = document.getElementById("visit-time");
  const bookingFeedback = document.getElementById("booking-feedback");

  // Rebuild the time dropdown for the currently selected doctor and date.
  function updateTimes() {
    // The doctor value is an object key; the date value is an array index.
    const date = doctors[doctorSelect.value].dates[dateSelect.value];
    // Remove old options before adding the new times.
    timeSelect.textContent = "";
    for (let i = 0; i < date.times.length; i++) {
      // Create an option, set its value and visible text, then add it to the dropdown.
      const option = document.createElement("option");
      option.value = date.times[i];
      option.textContent = date.times[i];
      timeSelect.appendChild(option);
    }
    bookingFeedback.textContent = "";
  }

  // Rebuild the dates when a different doctor is selected.
  function updateDates() {
    const doctor = doctors[doctorSelect.value];
    dateSelect.textContent = "";
    for (let i = 0; i < doctor.dates.length; i++) {
      const option = document.createElement("option");
      // Store the array index as the value; show the readable date as the text.
      option.value = i;
      option.textContent = doctor.dates[i].label;
      dateSelect.appendChild(option);
    }
    // Refresh the times too, because the selected date has changed.
    updateTimes();
  }

  // Register callbacks: these run later when the visitor changes a selection.
  doctorSelect.addEventListener("change", updateDates);
  dateSelect.addEventListener("change", updateTimes);
  // Clear the previous appointment summary when the chosen time changes.
  timeSelect.addEventListener("change", function () { bookingFeedback.textContent = ""; });
  // Show the selected details when the visitor submits; no booking is stored.
  bookingForm.addEventListener("submit", function (event) {
    // Keep submission on this page instead of reloading or navigating.
    event.preventDefault();
    const doctor = doctors[doctorSelect.value];
    bookingFeedback.textContent = "Selected appointment: " + doctor.name + " · " + doctor.dates[dateSelect.value].label + " · " + timeSelect.value + " (Toronto).";
  });
  // Run once on page load to fill the initially empty date and time dropdowns.
  updateDates();
}

// patient.html: preparation checklist, completion count, progress bar, and reset.
const checklistForm = document.getElementById("checklist-form");
if (checklistForm) {
  const checks = checklistForm.querySelectorAll('input[type="checkbox"]');
  // Count checked boxes, then update the text and progress bar.
  function updateProgress() {
    let completed = 0;
    for (let i = 0; i < checks.length; i++) {
      if (checks[i].checked) { completed++; }
    }
    document.getElementById("checklist-count").textContent = completed + " of " + checks.length + " steps complete";
    document.getElementById("checklist-progress").value = completed;
  }
  // Recount whenever a checkbox changes.
  checklistForm.addEventListener("change", updateProgress);
  checklistForm.addEventListener("reset", function (event) {
    // Reset manually so the progress reads the cleared boxes immediately.
    event.preventDefault();
    for (let i = 0; i < checks.length; i++) { checks[i].checked = false; }
    updateProgress();
  });
  // Set the initial progress when the page loads.
  updateProgress();
}

// ==================================================
// ACCOUNT.HTML — login and registration checks
// ==================================================
// account.html: login form feedback and password clearing; no authentication yet.
const loginForm = document.getElementById("login-form");
if (loginForm) {
  loginForm.addEventListener("submit", function (event) {
    event.preventDefault();
    document.getElementById("login-feedback").textContent = "Login details checked.";
    document.getElementById("login-password").value = "";
  });
}
// account.html: registration name and password checks; no account is stored.
const registerForm = document.getElementById("register-form");
if (registerForm) {
  registerForm.addEventListener("submit", function (event) {
    event.preventDefault();
    const password = document.getElementById("register-password");
    const confirm = document.getElementById("register-confirm");
    const feedback = document.getElementById("register-feedback");
    if (document.getElementById("register-name").value.trim() === "") {
      feedback.textContent = "Please enter your name.";
      return;
    }
    // Stop here if the two password entries differ.
    if (password.value !== confirm.value) {
      feedback.textContent = "The passwords do not match. Please try again.";
      return;
    }
    feedback.textContent = "Registration details checked.";
    // Clear both password fields after the checks succeed.
    password.value = "";
    confirm.value = "";
  });
}

// ==================================================
// PATIENT.HTML + TEAM.HTML — shared draft forms
// ==================================================
// patient.html + team.html: shared message, reply, and preparation-note draft handler.
const draftForms = document.querySelectorAll(".draft-form");
for (let i = 0; i < draftForms.length; i++) {
  draftForms[i].addEventListener("submit", function (event) {
    event.preventDefault();
    // currentTarget is the form whose submit listener is running.
    const form = event.currentTarget;
    // Read the draft and remove spaces from its beginning and end.
    const text = form.querySelector("textarea").value.trim();
    // data-feedback and data-preview in the HTML identify this form's output elements.
    const feedback = document.getElementById(form.dataset.feedback);
    const preview = document.getElementById(form.dataset.preview);
    // Reject a blank draft and hide any previous preview.
    if (text === "") {
      feedback.textContent = "Please write a message or preparation note to review.";
      preview.hidden = true;
      return;
    }
    // Instruction forms include a patient selection; message forms do not.
    const appointment = form.querySelector("select");
    // textContent displays typed text literally instead of treating it as HTML.
    // If a selection exists, put its text before the draft; otherwise show only the draft.
    preview.textContent = appointment ? appointment.value + ": " + text : text;
    preview.hidden = false;
    feedback.textContent = "Your draft is ready to review.";
  });
}
