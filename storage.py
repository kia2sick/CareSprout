"""Small JSON store for one running server process (no SQL)."""
import json
import os
import tempfile
from pathlib import Path
from threading import RLock

# Routes hold this lock from reading through writing to prevent lost updates
# between Waitress threads. Multiple server processes are not supported.
data_lock = RLock()


def validate_data(data):
    """Reject damaged structures rather than silently replacing saved records."""
    if not isinstance(data, dict) or set(data) != {"users", "appointments", "questions"}:
        raise ValueError("Invalid data file")
    for collection in data.values():
        if not isinstance(collection, list):
            raise ValueError("Invalid collection")
    ids = set()
    emails = set()
    for user in data["users"]:
        check_record(user, ["id", "name", "email", "password_hash"])
        if user["id"] in ids or user["email"] in emails:
            raise ValueError("Duplicate user")
        ids.add(user["id"])
        emails.add(user["email"])
    appointment_ids = set()
    for visit in data["appointments"]:
        check_record(visit, ["id", "user_id", "doctor", "date", "time", "location", "notes", "follow_up"])
        if visit["user_id"] not in ids or visit["id"] in appointment_ids:
            raise ValueError("Invalid appointment owner or ID")
        appointment_ids.add(visit["id"])
        if type(visit.get("cancelled")) is not bool or not isinstance(visit.get("tasks"), list):
            raise ValueError("Invalid appointment details")
        task_ids = set()
        for task in visit["tasks"]:
            check_record(task, ["id", "text"])
            if type(task.get("done")) is not bool or task["id"] in task_ids:
                raise ValueError("Invalid task")
            task_ids.add(task["id"])
    question_ids = set()
    for question in data["questions"]:
        check_record(question, ["id", "user_id", "text"])
        if question["user_id"] not in ids or type(question.get("answered")) is not bool or question["id"] in question_ids:
            raise ValueError("Invalid question")
        question_ids.add(question["id"])


def check_record(record, text_fields):
    if not isinstance(record, dict):
        raise ValueError("Invalid record")
    for key in text_fields:
        if not isinstance(record.get(key), str):
            raise ValueError("Invalid record field")


def load_data(filename):
    path = Path(filename)
    if not path.exists():
        return {"users": [], "appointments": [], "questions": []}
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    validate_data(data)
    return data


def save_data(filename, data):
    validate_data(data)
    path = Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Write beside the real file, then replace it only after the write succeeds.
    # A failed write must not truncate the previous data file.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
            temporary = handle.name
            json.dump(data, handle, ensure_ascii=False, indent=2)
        os.replace(temporary, path)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)
