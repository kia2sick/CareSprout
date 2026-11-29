// These functions are a starting point for appointment features.
// They work with values passed to them; they do not save data or change the page yet.

// Combine appointment details into a sentence for a future dashboard.
function describeAppointment(type, date) {
  return type + " on " + date;
}

// Count completed checklist items when an array of true/false values is provided.
function countCompleted(items) {
  let completed = 0;

  for (let i = 0; i < items.length; i++) {
    if (items[i] === true) {
      completed++;
    }
  }

  return completed;
}

// Tell the caller whether every item in a non-empty checklist is complete.
function isChecklistComplete(items) {
  return items.length > 0 && countCompleted(items) === items.length;
}
