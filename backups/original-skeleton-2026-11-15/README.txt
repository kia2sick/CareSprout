CareSprout starter skeleton

Open index.html in your browser or with VS Code Live Server. script.js is linked using defer; open both files in VS Code to study and edit them.

This is an early skeleton, not a working appointment system. The account and appointment buttons are disabled because there is no server, storage, or authentication yet. Checklist boxes can be checked in the browser, but their state is not saved. The JavaScript functions are examples for future features and are not connected to the page yet.

Test examples in the browser console:
describeAppointment("Consultation", "November 12")
countCompleted([true, false, true])
isChecklistComplete([true, true])

Next steps: add CSS, then connect page interactions as you cover the DOM and events. Add server-side accounts and persistence only when those topics are covered.
