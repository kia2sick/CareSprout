// Loaded with defer by account.html, patient.html, and team.html.
// index.html has no JavaScript. Changes stay on the current page; no server or storage.

// ==================================================
// PATIENT.HTML — personal question list (no storage)
// ==================================================
const questionForm = document.getElementById("question-form");
if (questionForm) {
  const questions = [];
  let editingIndex = -1; // -1 means the form adds a new question.
  const questionInput = document.getElementById("question-text");
  const questionList = document.getElementById("question-list");
  const questionFeedback = document.getElementById("question-feedback");
  const questionSubmit = document.getElementById("question-submit");
  const questionCancel = document.getElementById("question-cancel");

  function updateQuestionCount() {
    let answered = 0;
    for (let i = 0; i < questions.length; i++) {
      if (questions[i].answered) { answered++; }
    }
    document.getElementById("question-count").textContent = questions.length + " questions · " + answered + " answered";
    document.getElementById("question-empty").hidden = questions.length > 0;
  }

  function resetQuestionEditor() {
    editingIndex = -1;
    questionInput.value = "";
    questionSubmit.textContent = "Add question";
    questionCancel.hidden = true;
  }

  // Rebuild the short list from the array after adding, editing, or removing.
  function showQuestions() {
    questionList.textContent = "";
    for (let i = 0; i < questions.length; i++) {
      const item = document.createElement("li");
      const row = document.createElement("div");
      row.className = "check-row";
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.id = "question-answered-" + i;
      checkbox.checked = questions[i].answered;
      const label = document.createElement("label");
      label.htmlFor = checkbox.id;
      label.textContent = questions[i].text;
      checkbox.addEventListener("change", function (event) {
        // target is the checkbox that changed; checked is its new state.
        questions[i].answered = event.target.checked;
        updateQuestionCount();
      });
      row.appendChild(checkbox);
      row.appendChild(label);
      item.appendChild(row);

      const actions = document.createElement("div");
      actions.className = "actions";
      const editButton = document.createElement("button");
      editButton.type = "button";
      editButton.className = "button secondary small";
      editButton.textContent = "Edit";
      editButton.addEventListener("click", function () {
        editingIndex = i;
        questionInput.value = questions[i].text;
        questionSubmit.textContent = "Save changes";
        questionCancel.hidden = false;
        questionFeedback.textContent = "Editing a question. Save your changes or cancel.";
        questionInput.focus();
      });
      const removeButton = document.createElement("button");
      removeButton.type = "button";
      removeButton.className = "button secondary small";
      removeButton.textContent = "Remove";
      removeButton.addEventListener("click", function () {
        // splice removes one array item. Reset editing because indices change.
        questions.splice(i, 1);
        resetQuestionEditor();
        showQuestions();
        questionFeedback.textContent = "Question removed. Any open edit was cancelled.";
        questionInput.focus();
      });
      actions.appendChild(editButton);
      actions.appendChild(removeButton);
      item.appendChild(actions);
      questionList.appendChild(item);
    }
    updateQuestionCount();
  }

  questionForm.addEventListener("submit", function (event) {
    event.preventDefault();
    const text = questionInput.value.trim();
    if (text === "") {
      questionFeedback.textContent = "Please write a question before adding it.";
      questionInput.focus();
      return;
    }
    // Check the length in JavaScript too, including text loaded by an Edit button.
    if (text.length > 200) {
      questionFeedback.textContent = "Please shorten your question to 200 characters or fewer.";
      questionInput.focus();
      return;
    }
    if (editingIndex === -1) {
      questions.push({ text: text, answered: false });
      questionFeedback.textContent = "Question added to this page only. It has not been saved or sent.";
    } else {
      questions[editingIndex].text = text;
      questionFeedback.textContent = "Question updated on this page only.";
    }
    resetQuestionEditor();
    showQuestions();
    questionInput.focus();
  });

  function cancelQuestionEdit() {
    resetQuestionEditor();
    questionFeedback.textContent = "Edit cancelled. Your original question is unchanged.";
    questionInput.focus();
  }
  questionCancel.addEventListener("click", cancelQuestionEdit);
  questionInput.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && editingIndex !== -1) {
      event.preventDefault();
      cancelQuestionEdit();
    }
  });
  questionInput.addEventListener("focus", function () {
    document.getElementById("question-help").textContent = "Press Enter to submit. While editing, press Escape to cancel. Nothing is saved yet.";
  });
  showQuestions();
}

// ==================================================
// ACCOUNT.HTML — login and registration checks
// ==================================================
// account.html: login form feedback and password clearing; no authentication yet.
const loginForm = document.getElementById("login-form");
if (loginForm) {
  loginForm.addEventListener("submit", function (event) {
    event.preventDefault();
    const password = document.getElementById("login-password");
    // \S means a non-whitespace character. This checks input, not credentials.
    if (!/\S/.test(password.value)) {
      document.getElementById("login-feedback").textContent = "Please enter a dummy password, not just spaces.";
      password.focus();
      return;
    }
    document.getElementById("login-feedback").textContent = "Demo input checks passed. No login occurred.";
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
    const name = document.getElementById("register-name");
    // \s+ matches one or more whitespace characters; g replaces every match.
    // Normalize names only. Passwords must keep exactly what the user typed.
    const cleanName = name.value.trim().replace(/\s+/g, " ");
    if (cleanName.length < 2 || cleanName.length > 80) {
      feedback.textContent = "Please enter a fictional name with 2 to 80 characters, not just spaces.";
      name.focus();
      return;
    }
    if (password.value.length < 8 || !/\S/.test(password.value)) {
      feedback.textContent = "Please use a dummy password with at least 8 characters and at least one non-space character.";
      password.focus();
      return;
    }
    // Stop here if the two password entries differ.
    if (password.value !== confirm.value) {
      feedback.textContent = "The passwords do not match. Please try again.";
      confirm.focus();
      return;
    }
    name.value = cleanName;
    feedback.textContent = "Demo input checks passed. No account was created or saved.";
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
    const draftInput = form.querySelector("textarea");
    const text = draftInput.value.trim();
    // data-feedback and data-preview in the HTML identify this form's output elements.
    const feedback = document.getElementById(form.dataset.feedback);
    const preview = document.getElementById(form.dataset.preview);
    // Reject a blank draft and hide any previous preview.
    if (text === "") {
      feedback.textContent = "Please write a message or preparation note to review.";
      preview.hidden = true;
      draftInput.focus();
      return;
    }
    if (text.length > draftInput.maxLength) {
      feedback.textContent = "Please shorten your draft to " + draftInput.maxLength + " characters or fewer.";
      preview.hidden = true;
      draftInput.focus();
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
