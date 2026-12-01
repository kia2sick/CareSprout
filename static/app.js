// The server saves records. JavaScript only improves feedback and filtering.
const forms = document.querySelectorAll("form[data-validate]");
for (let i = 0; i < forms.length; i++) {
  forms[i].addEventListener("submit", function (event) {
    const form = event.currentTarget;
    const inputs = form.querySelectorAll("input:not([type='hidden']), textarea");
    const feedback = form.querySelector(".feedback");
    for (let j = 0; j < inputs.length; j++) {
      const input = inputs[j];
      if (input.required && input.value.trim() === "") {
        event.preventDefault();
        feedback.textContent = "Please complete this field with more than spaces.";
        input.focus();
        return;
      }
    }
    const confirm = form.querySelector("input[name='confirm']");
    if (confirm && confirm.value !== form.querySelector("input[name='password']").value) {
      event.preventDefault();
      feedback.textContent = "The passwords do not match.";
      confirm.focus();
      return;
    }
    // No preventDefault here: valid forms must reach Flask for independent checks.
  });
}

const toggles = document.querySelectorAll("button[data-toggle]");
for (let i = 0; i < toggles.length; i++) {
  const button = toggles[i];
  const panel = document.getElementById(button.dataset.toggle);
  if (panel) {
    button.hidden = false;
    panel.hidden = true;
    button.addEventListener("click", function () {
      panel.hidden = !panel.hidden;
      button.setAttribute("aria-expanded", String(!panel.hidden));
      button.textContent = panel.hidden ? "Show guidance" : "Hide guidance";
    });
  }
}

// These filters update existing server-rendered cards without changing saved data.
const visitFilter = document.getElementById("appointment-filter");
if (visitFilter) {
  visitFilter.hidden = false;
  function filterVisits() {
    const cards = document.querySelectorAll(".appointment-card");
    let visible = 0;
    for (let i = 0; i < cards.length; i++) {
      cards[i].hidden = visitFilter.value !== "all" && cards[i].dataset.status !== visitFilter.value;
      if (!cards[i].hidden) { visible++; }
    }
    document.getElementById("appointment-count").textContent = visible + " appointments shown";
  }
  visitFilter.addEventListener("change", filterVisits);
  filterVisits();
}
const taskFilter = document.getElementById("task-filter");
if (taskFilter) {
  taskFilter.hidden = false;
  taskFilter.addEventListener("change", function () {
    const tasks = document.querySelectorAll(".task-item");
    let visible = 0;
    for (let i = 0; i < tasks.length; i++) {
      tasks[i].hidden = taskFilter.value === "unfinished" && tasks[i].dataset.done === "yes";
      if (!tasks[i].hidden) { visible++; }
    }
    document.getElementById("task-count").textContent = visible + " tasks shown (" + taskFilter.value + ")";
  });
}
const labels = document.querySelectorAll(".js-only");
for (let i = 0; i < labels.length; i++) { labels[i].hidden = false; }
const error = document.getElementById("server-error");
if (error) { error.focus(); }
