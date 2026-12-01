// Patient-owned demo data. Arrays live in memory only; reload restores examples.
const appointments = [
  { doctor: "Dr. Patricia Duroseau", date: "2026-12-08", time: "10:00", location: "Demo clinic, room 204", cancelled: false,
    tasks: [{ text: "Check the clinic address", done: false }], notes: "", followUp: "" },
  { doctor: "Dr. Sam Rivera", date: "2026-11-20", time: "14:00", location: "Demo clinic, room 102", cancelled: false,
    tasks: [], notes: "Example: I asked the questions on my list.", followUp: "Example: check the date of my next visit." }
];
let editingAppointment = -1;
const appointmentForm = document.getElementById("appointment-form");
const doctorInput = document.getElementById("appointment-doctor");
const dateInput = document.getElementById("appointment-date");
const timeInput = document.getElementById("appointment-time");
const locationInput = document.getElementById("appointment-location");
const appointmentFeedback = document.getElementById("appointment-feedback");
const appointmentFilter = document.getElementById("appointment-filter");
const visitSelect = document.getElementById("selected-visit");
const taskInput = document.getElementById("task-text");
const taskFilter = document.getElementById("task-filter");
const notesInput = document.getElementById("visit-notes");
const followUpInput = document.getElementById("visit-follow-up");

// Toggle a short guide using a CSS class; the button stays keyboard accessible.
const helpToggle = document.getElementById("help-toggle");
const helpPanel = document.getElementById("dashboard-help-panel");
helpToggle.addEventListener("click", function () {
  const opening = helpPanel.classList.contains("is-hidden");
  helpPanel.classList.toggle("is-hidden");
  helpToggle.setAttribute("aria-expanded", String(opening));
  helpToggle.textContent = opening ? "Hide guidance" : "How do I use this space?";
});

// A newer action restarts the timer instead of letting an old timer hide it early.
let noticeTimer;
const actionNotice = document.getElementById("action-notice");
function showActionNotice(message) {
  clearTimeout(noticeTimer);
  actionNotice.textContent = message;
  actionNotice.classList.add("is-visible");
  noticeTimer = setTimeout(function () {
    actionNotice.classList.remove("is-visible");
    actionNotice.textContent = "";
  }, 5000);
  // The full confirmation also stays beside the form after this notice disappears.
}

// These small helpers avoid repeating the same element creation steps.
function addText(parent, tag, text) {
  const element = document.createElement(tag);
  element.textContent = text; // Typed text must not be interpreted as HTML.
  parent.appendChild(element);
  return element;
}
function addButton(parent, text, handler) {
  const button = addText(parent, "button", text);
  button.type = "button";
  button.className = "button secondary small";
  button.addEventListener("click", handler);
}
function appointmentLabel(appointment) {
  return appointment.doctor + " · " + appointment.date + " · " + appointment.time;
}
function resetAppointmentEditor() {
  editingAppointment = -1;
  appointmentForm.reset();
  document.getElementById("appointment-submit").textContent = "Add to tracker";
  document.getElementById("appointment-cancel-edit").hidden = true;
}

function showAppointments() {
  const list = document.getElementById("appointment-list");
  list.textContent = "";
  // YYYY-MM-DD dates sort alphabetically in the same order as calendar dates.
  // Build today's date locally, avoiding UTC conversion around midnight.
  const now = new Date();
  let month = String(now.getMonth() + 1);
  let day = String(now.getDate());
  if (month.length === 1) { month = "0" + month; }
  if (day.length === 1) { day = "0" + day; }
  const today = now.getFullYear() + "-" + month + "-" + day;
  for (let i = 0; i < appointments.length; i++) {
    const appointment = appointments[i];
    const filter = appointmentFilter.value;
    if (filter === "upcoming" && (appointment.cancelled || appointment.date < today)) { continue; }
    if (filter === "past" && (appointment.cancelled || appointment.date >= today)) { continue; }
    if (filter === "cancelled" && !appointment.cancelled) { continue; }
    const item = document.createElement("li");
    addText(item, "h3", appointment.doctor);
    addText(item, "p", appointment.date + " · " + appointment.time + " · " + appointment.location);
    addText(item, "p", appointment.cancelled ? "Marked cancelled in this tracker only" : "Patient-recorded visit");
    const actions = document.createElement("div");
    actions.className = "actions";
    addButton(actions, "View preparation & notes", function () {
      visitSelect.value = i;
      showSelectedVisit();
      visitSelect.focus();
    });
    if (!appointment.cancelled) {
      addButton(actions, "Edit", function () {
        editingAppointment = i;
        doctorInput.value = appointment.doctor;
        dateInput.value = appointment.date;
        timeInput.value = appointment.time;
        locationInput.value = appointment.location;
        document.getElementById("appointment-submit").textContent = "Update tracker entry";
        document.getElementById("appointment-cancel-edit").hidden = false;
        appointmentFeedback.textContent = "Editing this tracker entry does not reschedule your clinic visit.";
        doctorInput.focus();
      });
      addButton(actions, "Mark cancelled", function () {
        appointment.cancelled = true;
        if (editingAppointment === i) { resetAppointmentEditor(); }
        showAppointments();
        showSelectedVisit();
        appointmentFeedback.textContent = "Marked cancelled in this tracker only. Contact your clinic to cancel the real visit.";
        doctorInput.focus();
      });
    } else {
      addButton(actions, "Undo cancellation mark", function () {
        appointment.cancelled = false;
        showAppointments();
        showSelectedVisit();
        appointmentFeedback.textContent = "Cancellation mark removed in this tracker only.";
        doctorInput.focus();
      });
    }
    item.appendChild(actions);
    list.appendChild(item);
  }
  document.getElementById("appointment-empty").hidden = list.children.length > 0;
}

function showVisitOptions() {
  const previous = visitSelect.value;
  visitSelect.textContent = "";
  for (let i = 0; i < appointments.length; i++) {
    const option = addText(visitSelect, "option", appointmentLabel(appointments[i]));
    option.value = i;
  }
  if (previous !== "") { visitSelect.value = previous; }
}
function showTasks() {
  const appointment = appointments[visitSelect.value];
  const list = document.getElementById("task-list");
  list.textContent = "";
  let completed = 0;
  for (let i = 0; i < appointment.tasks.length; i++) {
    const task = appointment.tasks[i];
    if (task.done) { completed++; }
    if (taskFilter.value === "unfinished" && task.done) { continue; }
    const item = document.createElement("li");
    const row = document.createElement("div");
    row.className = "check-row";
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.id = "visit-task-" + i;
    checkbox.checked = task.done;
    checkbox.addEventListener("change", function (event) {
      task.done = event.target.checked;
      showTasks();
      // The filter may remove the checkbox just used; focus the stable filter.
      taskFilter.focus();
    });
    row.appendChild(checkbox);
    const label = addText(row, "label", task.text);
    label.htmlFor = checkbox.id;
    item.appendChild(row);
    addButton(item, "Remove task", function () {
      appointment.tasks.splice(i, 1);
      showTasks();
      taskInput.focus();
    });
    list.appendChild(item);
  }
  document.getElementById("task-count").textContent = completed + " of " + appointment.tasks.length + " tasks complete";
  document.getElementById("task-empty").hidden = list.children.length > 0;
}
function showNotePreviews() {
  const appointment = appointments[visitSelect.value];
  document.getElementById("notes-preview").textContent = appointment.notes || "No personal takeaways yet.";
  document.getElementById("follow-up-preview").textContent = appointment.followUp || "No follow-up tasks yet.";
}
function showSelectedVisit() {
  const appointment = appointments[visitSelect.value];
  document.getElementById("selected-visit-status").textContent = appointmentLabel(appointment) + (appointment.cancelled ? " · Marked cancelled" : " · Patient-recorded visit");
  taskInput.value = "";
  document.getElementById("task-feedback").textContent = "";
  document.getElementById("notes-feedback").textContent = "";
  notesInput.value = appointment.notes;
  followUpInput.value = appointment.followUp;
  showTasks();
  showNotePreviews();
}

appointmentForm.addEventListener("submit", function (event) {
  event.preventDefault();
  if (doctorInput.value.trim() === "" || doctorInput.value.length > 80) {
    appointmentFeedback.textContent = "Enter a doctor or clinic name, up to 80 characters.";
    doctorInput.focus();
    return;
  }
  if (locationInput.value.trim() === "" || locationInput.value.length > 120) {
    appointmentFeedback.textContent = "Enter a location, up to 120 characters.";
    locationInput.focus();
    return;
  }
  let appointment;
  if (editingAppointment === -1) {
    appointment = { tasks: [], notes: "", followUp: "", cancelled: false };
    appointments.push(appointment);
  } else {
    appointment = appointments[editingAppointment];
  }
  appointment.doctor = doctorInput.value.trim();
  appointment.date = dateInput.value;
  appointment.time = timeInput.value;
  appointment.location = locationInput.value.trim();
  resetAppointmentEditor();
  showVisitOptions();
  visitSelect.value = appointments.indexOf(appointment);
  showAppointments();
  showSelectedVisit();
  appointmentFeedback.textContent = "Tracker entry updated on this page only. No clinic booking was made or changed.";
  showActionNotice("Tracker updated on this page only.");
});
document.getElementById("appointment-cancel-edit").addEventListener("click", function () {
  resetAppointmentEditor();
  appointmentFeedback.textContent = "Edit cancelled. The tracker entry is unchanged.";
  doctorInput.focus();
});
appointmentFilter.addEventListener("change", showAppointments);
visitSelect.addEventListener("change", showSelectedVisit);
taskFilter.addEventListener("change", showTasks);
document.getElementById("task-form").addEventListener("submit", function (event) {
  event.preventDefault();
  const text = taskInput.value.trim();
  if (text === "" || text.length > 200) {
    document.getElementById("task-feedback").textContent = "Enter a task with 1 to 200 characters, not just spaces.";
    taskInput.focus();
    return;
  }
  appointments[visitSelect.value].tasks.push({ text: text, done: false });
  taskInput.value = "";
  showTasks();
  document.getElementById("task-feedback").textContent = "Task added to the selected visit on this page only.";
  showActionNotice("Preparation task added on this page only.");
  taskInput.focus();
});
document.getElementById("notes-form").addEventListener("submit", function (event) {
  event.preventDefault();
  if (notesInput.value.length > 2000 || followUpInput.value.length > 1000) {
    document.getElementById("notes-feedback").textContent = "Limit takeaways to 2000 characters and follow-up tasks to 1000.";
    if (notesInput.value.length > 2000) { notesInput.focus(); } else { followUpInput.focus(); }
    return;
  }
  const appointment = appointments[visitSelect.value];
  appointment.notes = notesInput.value.trim();
  appointment.followUp = followUpInput.value.trim();
  showNotePreviews();
  document.getElementById("notes-feedback").textContent = "Notes kept on this page only. Reloading will clear your changes.";
  showActionNotice("Notes updated on this page only.");
});
showVisitOptions();
showAppointments();
showSelectedVisit();
