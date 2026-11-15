// Every change stays in the current page. There is no server or browser storage.

// Each fictional doctor has their own available dates and times.
const doctors = {
  chen: {
    name: "Dr. Maya Chen",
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
const bookingForm = document.getElementById("booking-form");
if (bookingForm) {
  const doctorSelect = document.getElementById("doctor");
  const dateSelect = document.getElementById("visit-date");
  const timeSelect = document.getElementById("visit-time");
  const bookingFeedback = document.getElementById("booking-feedback");

  function updateTimes() {
    const date = doctors[doctorSelect.value].dates[dateSelect.value];
    timeSelect.textContent = "";
    for (let i = 0; i < date.times.length; i++) {
      const option = document.createElement("option");
      option.value = date.times[i];
      option.textContent = date.times[i];
      timeSelect.appendChild(option);
    }
    bookingFeedback.textContent = "";
  }

  function updateDates() {
    const doctor = doctors[doctorSelect.value];
    dateSelect.textContent = "";
    for (let i = 0; i < doctor.dates.length; i++) {
      const option = document.createElement("option");
      option.value = i;
      option.textContent = doctor.dates[i].label;
      dateSelect.appendChild(option);
    }
    updateTimes();
  }

  doctorSelect.addEventListener("change", updateDates);
  dateSelect.addEventListener("change", updateTimes);
  timeSelect.addEventListener("change", function () { bookingFeedback.textContent = ""; });
  bookingForm.addEventListener("submit", function (event) {
    event.preventDefault();
    const doctor = doctors[doctorSelect.value];
    bookingFeedback.textContent = "Preview only: " + doctor.name + " · " + doctor.dates[dateSelect.value].label + " · " + timeSelect.value + " (Toronto). No appointment has been booked.";
  });
  updateDates();
}

const checklistForm = document.getElementById("checklist-form");
if (checklistForm) {
  const checks = checklistForm.querySelectorAll('input[type="checkbox"]');
  function updateProgress() {
    let completed = 0;
    for (let i = 0; i < checks.length; i++) {
      if (checks[i].checked) { completed++; }
    }
    document.getElementById("checklist-count").textContent = completed + " of " + checks.length + " steps complete";
    document.getElementById("checklist-progress").value = completed;
  }
  checklistForm.addEventListener("change", updateProgress);
  checklistForm.addEventListener("reset", function (event) {
    // Reset manually so the progress reads the cleared boxes immediately.
    event.preventDefault();
    for (let i = 0; i < checks.length; i++) { checks[i].checked = false; }
    updateProgress();
  });
  updateProgress();
}

// One short shared handler serves message, reply, and instruction previews.
const draftForms = document.querySelectorAll(".draft-form");
for (let i = 0; i < draftForms.length; i++) {
  draftForms[i].addEventListener("submit", function (event) {
    event.preventDefault();
    const form = event.currentTarget;
    const text = form.querySelector("textarea").value.trim();
    const feedback = document.getElementById(form.dataset.feedback);
    const preview = document.getElementById(form.dataset.preview);
    if (text === "") {
      feedback.textContent = "Please write some fictional text to preview.";
      preview.hidden = true;
      return;
    }
    const appointment = form.querySelector("select");
    // textContent displays typed text literally instead of treating it as HTML.
    preview.textContent = appointment ? appointment.value + ": " + text : text;
    preview.hidden = false;
    feedback.textContent = "Preview only. This draft has not been sent, published, or saved.";
  });
}

const loginForm = document.getElementById("login-form");
if (loginForm) {
  loginForm.addEventListener("submit", function (event) {
    event.preventDefault();
    document.getElementById("login-feedback").textContent = "Demo form checked. No login occurred. Explore a public sample dashboard below.";
    document.getElementById("login-password").value = "";
  });
}
const registerForm = document.getElementById("register-form");
if (registerForm) {
  registerForm.addEventListener("submit", function (event) {
    event.preventDefault();
    const password = document.getElementById("register-password");
    const confirm = document.getElementById("register-confirm");
    const feedback = document.getElementById("register-feedback");
    if (document.getElementById("register-name").value.trim() === "") {
      feedback.textContent = "Please enter a fictional name.";
      return;
    }
    if (password.value !== confirm.value) {
      feedback.textContent = "The dummy passwords do not match. Please try again.";
      return;
    }
    feedback.textContent = "Demo form checked. No account was created and no information was saved.";
    password.value = "";
    confirm.value = "";
  });
}
