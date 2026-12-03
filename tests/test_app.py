"""Run with: python -m unittest discover -s tests -v. No real records are used."""
import tempfile
import unittest
from pathlib import Path

from werkzeug.security import check_password_hash, generate_password_hash

from app import create_app
from create_doctor import create_doctor_account
from storage import load_data


class CareSproutTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / "data.json"
        self.config = {"TESTING": True, "SECRET_KEY": "test-only-not-a-deployment-secret", "DATA_FILE": str(self.path)}
        self.app = create_app(self.config)
        self.client = self.app.test_client()

    def tearDown(self):
        self.folder.cleanup()

    def post(self, path, values=None, client=None):
        client = client or self.client
        client.get("/")
        with client.session_transaction() as session:
            token = session["csrf_token"]
        return client.post(path, data=dict(values or {}, csrf_token=token))

    def register(self, email="alex@example.com", client=None):
        return self.post("/register", {"name": "Alex Example", "email": email,
                                      "password": "Fictional!234", "confirm": "Fictional!234"}, client)

    def visit(self):
        response = self.post("/appointments/new", {"doctor": "Dr. Example", "date": "2026-12-10",
                                                  "time": "10:30", "location": "Fictional clinic"})
        self.assertEqual(response.status_code, 302)
        return response.location

    def test_public_pages_and_private_redirect(self):
        for path in ("/", "/about", "/care-space", "/account", "/team"):
            self.assertEqual(self.client.get(path).status_code, 200)
        for path in ("/patient", "/appointments/new", "/appointments/unknown"):
            self.assertEqual(self.client.get(path).location, "/account")
        self.assertEqual(self.client.get("/patient.html").location, "/patient")

    def test_register_hash_login_logout_and_reload(self):
        response = self.register()
        self.assertEqual(response.location, "/patient")
        user = load_data(self.path)["users"][0]
        self.assertNotIn("password", user)
        self.assertNotEqual(user["password_hash"], "Fictional!234")
        self.assertTrue(check_password_hash(user["password_hash"], "Fictional!234"))
        self.assertEqual(self.client.get("/patient").status_code, 200)
        self.assertEqual(self.post("/logout").status_code, 302)
        self.assertEqual(self.client.get("/patient").location, "/account")
        fresh = create_app(self.config).test_client()
        self.assertEqual(self.post("/login", {"email": "ALEX@example.com", "password": "Fictional!234"}, fresh).status_code, 302)
        self.assertEqual(fresh.get("/patient").status_code, 200)

    def test_invalid_registration_does_not_write(self):
        values = {"name": "  ", "email": "not-email", "password": "short", "confirm": "wrong"}
        self.assertEqual(self.post("/register", values).status_code, 400)
        self.assertFalse(self.path.exists())
        self.register()
        before = self.path.read_bytes()
        self.assertEqual(self.register().status_code, 400)
        self.assertEqual(before, self.path.read_bytes())

    def test_registration_independent_checks(self):
        base = {"name": "Renée O'Neil", "email": "test@example.com", "password": "Fictional!234", "confirm": "Fictional!234"}
        for key, value in (("email", "wrong"), ("password", "        "), ("confirm", "different"), ("name", "a")):
            values = dict(base)
            values[key] = value
            self.assertEqual(self.post("/register", values).status_code, 400)
        self.assertEqual(self.post("/register", base).status_code, 302)

    def test_login_error_is_generic(self):
        self.register()
        self.post("/logout")
        for values in ({}, {"email": "alex@example.com", "password": "wrong"}):
            response = self.post("/login", values)
            self.assertEqual(response.status_code, 400)
            self.assertIn(b"Email or password is incorrect", response.data)

    def test_csrf_and_get_cannot_mutate(self):
        self.register()
        before = self.path.read_bytes()
        self.assertEqual(self.client.post("/appointments/new", data={}).status_code, 400)
        self.assertEqual(self.client.post("/appointments/new", data={"csrf_token": "é"}).status_code, 400)
        self.assertEqual(self.client.get("/logout").status_code, 405)
        self.assertEqual(before, self.path.read_bytes())

    def test_appointment_crud_and_status(self):
        self.register()
        path = self.visit()
        self.assertIn(b"Dr. Example", self.client.get(path).data)
        self.assertEqual(self.post(path + "/edit", {"doctor": "Dr. Updated", "date": "2026-12-12", "time": "11:00", "location": "Room 3"}).status_code, 302)
        self.assertIn(b"Dr. Updated", self.client.get(path).data)
        self.post(path + "/status", {"action": "cancel"})
        self.assertTrue(load_data(self.path)["appointments"][0]["cancelled"])
        self.post(path + "/status", {"action": "restore"})
        self.assertFalse(load_data(self.path)["appointments"][0]["cancelled"])
        self.assertEqual(self.post(path + "/status", {"action": "bad"}).status_code, 400)
        self.assertEqual(self.post(path + "/delete").location, "/patient")
        self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(load_data(self.path)["appointments"], [])

    def test_recorded_visit_edits_survive_logout_and_login(self):
        self.register()
        path = self.visit()
        values = {"doctor": "Dr. Example", "date": "2099-12-12", "time": "11:00", "location": "Updated room 9"}
        self.assertEqual(self.post(path + "/edit", values).status_code, 302)
        self.post("/logout")
        self.assertEqual(self.client.get(path).location, "/account")
        fresh = create_app(self.config).test_client()
        self.assertEqual(self.post("/login", {"email": "alex@example.com", "password": "Fictional!234"}, fresh).status_code, 302)
        self.assertIn(b"Updated room 9", fresh.get("/patient").data)
        self.assertIn(b"Updated room 9", fresh.get(path).data)

    def test_cancelling_releases_slot_and_restore_cannot_overbook(self):
        from booking import available_slots

        self.register()
        slot = next(iter(available_slots([], ("patricia",))))
        form = {"service": "General checkup", "provider": "patricia", "slot": slot, "day": slot.split("/")[0]}
        path = self.post("/book", form).location
        self.assertIn(b"Open next appointment", self.client.get("/patient").data)
        self.assertEqual(self.client.get(path + "/cancel").status_code, 200)
        self.assertFalse(load_data(self.path)["appointments"][0]["cancelled"])
        other = self.app.test_client()
        self.register("other@example.com", other)
        self.assertEqual(other.get(path + "/cancel").status_code, 404)
        self.assertEqual(self.post("/book", form, other).status_code, 400)
        self.assertEqual(self.post(path + "/status", {"action": "cancel"}).status_code, 302)
        self.assertNotIn(b"Open next appointment", self.client.get("/patient").data)
        self.assertEqual(self.post("/book", form, other).status_code, 302)
        self.assertEqual(self.post(path + "/status", {"action": "restore"}).status_code, 302)
        self.assertTrue(load_data(self.path)["appointments"][0]["cancelled"])

    def test_invalid_appointments_preserve_original_data(self):
        self.register()
        path = self.visit()
        before = self.path.read_bytes()
        for values in ({}, {"doctor": "Dr. Example", "date": "2026-02-30", "time": "99:00", "location": "Room 2"},
                       {"doctor": "Dr. Example", "date": "1999-01-01", "time": "10:00", "location": "Room 2"}):
            for target in ("/appointments/new", path + "/edit"):
                self.assertEqual(self.post(target, values).status_code, 400)
        self.assertEqual(self.path.read_bytes(), before)

    def test_tasks_and_notes_persist_and_stay_on_their_visit(self):
        self.register()
        path = self.visit()
        second = self.visit()
        self.assertEqual(self.post(path + "/tasks", {"text": "Review the location"}).status_code, 302)
        task = load_data(self.path)["appointments"][0]["tasks"][0]
        self.post(path + "/tasks/" + task["id"] + "/toggle")
        self.assertTrue(load_data(self.path)["appointments"][0]["tasks"][0]["done"])
        self.assertEqual(self.post(path + "/notes", {"notes": "Unique fictional takeaway 472", "follow_up": "My task"}).status_code, 302)
        self.assertIn(b"Unique fictional takeaway 472", self.client.get(path).data)
        self.assertNotIn(b"Unique fictional takeaway 472", self.client.get(second).data)
        self.assertEqual(self.post(path + "/tasks", {"text": " "}).status_code, 400)
        self.assertEqual(self.post(path + "/notes", {"notes": "x" * 2001}).status_code, 400)
        self.post(path + "/notes", {})
        self.assertEqual(load_data(self.path)["appointments"][0]["notes"], "")
        self.post(path + "/tasks/" + task["id"] + "/delete")
        self.assertEqual(load_data(self.path)["appointments"][0]["tasks"], [])

    def test_questions_crud(self):
        self.register()
        self.assertEqual(self.post("/questions", {"text": "Where is the room?"}).status_code, 302)
        question = load_data(self.path)["questions"][0]
        path = "/questions/" + question["id"]
        self.assertEqual(self.client.get(path + "/edit").status_code, 200)
        self.post(path + "/edit", {"text": "What is the location?"})
        self.post(path + "/toggle")
        self.assertTrue(load_data(self.path)["questions"][0]["answered"])
        self.assertEqual(self.post(path + "/edit", {"text": " "}).status_code, 400)
        self.assertEqual(self.post("/questions", {"text": "x" * 201}).status_code, 400)
        self.post(path + "/delete")
        self.assertEqual(load_data(self.path)["questions"], [])

    def test_second_user_cannot_read_or_change_any_owned_record(self):
        self.register()
        path = self.visit()
        self.post(path + "/tasks", {"text": "Private task"})
        self.post(path + "/notes", {"notes": "Private takeaway"})
        self.post("/questions", {"text": "Private question"})
        data = load_data(self.path)
        task_id = data["appointments"][0]["tasks"][0]["id"]
        question_path = "/questions/" + data["questions"][0]["id"]
        other = self.app.test_client()
        self.register("other@example.com", other)
        before = self.path.read_bytes()
        for target in (path, path + "/edit", question_path + "/edit"):
            self.assertEqual(other.get(target).status_code, 404)
        targets = (path + "/edit", path + "/status", path + "/delete", path + "/tasks", path + "/notes",
                   path + "/tasks/" + task_id + "/toggle", path + "/tasks/" + task_id + "/delete",
                   question_path + "/edit", question_path + "/toggle", question_path + "/delete")
        for target in targets:
            self.assertEqual(self.post(target, {"user_id": data["users"][0]["id"]}, other).status_code, 404)
        self.assertNotIn(b"Private question", other.get("/patient").data)
        self.assertEqual(self.path.read_bytes(), before)

    def test_html_is_escaped(self):
        self.register()
        path = self.visit()
        payload = '<script>alert("example")</script>'
        self.post(path + "/tasks", {"text": payload})
        self.post(path + "/notes", {"notes": payload})
        self.post("/questions", {"text": payload})
        for target in (path, "/patient"):
            response = self.client.get(target)
            self.assertNotIn(payload.encode(), response.data)
            self.assertIn(b"&lt;script&gt;", response.data)

    def test_missing_records_invalid_action_and_large_submission(self):
        self.register()
        path = self.visit()
        self.assertEqual(self.client.get("/appointments/no-such-record").status_code, 404)
        self.assertEqual(self.post(path + "/tasks/missing/toggle").status_code, 404)
        self.assertEqual(self.post(path + "/tasks/missing/invalid").status_code, 400)
        self.assertEqual(self.post("/questions", {"text": "x" * 70000}).status_code, 413)

    def test_corrupt_storage_is_not_reset_or_overwritten(self):
        for content in ('{broken', '{"users": "bad", "appointments": [], "questions": []}'):
            self.path.write_text(content, encoding="utf-8")
            with self.assertLogs(self.app.logger, level="ERROR"):
                response = self.client.get("/patient")
            self.assertEqual(response.status_code, 503)
            self.assertEqual(self.path.read_text(encoding="utf-8"), content)

    def test_security_headers_and_production_defaults(self):
        response = self.client.get("/")
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")
        self.assertFalse(self.app.debug)
        self.assertTrue(self.app.config["SESSION_COOKIE_HTTPONLY"])
        self.assertEqual(self.app.config["SESSION_COOKIE_SAMESITE"], "Lax")
        response = self.client.get("/static/app.js")
        self.assertEqual(response.status_code, 200)
        response.close()

    def test_mock_booking_and_doctor_schedule(self):
        self.app.config.update(DOCTOR_EMAIL="doctor@example.com", DOCTOR_PROVIDER="patricia",
                               DOCTOR_PASSWORD_HASH=generate_password_hash("fictional-doctor-password"))
        self.register()
        choices = self.client.get("/book", query_string={"service": "General checkup", "provider": "any"})
        self.assertEqual(choices.status_code, 200)
        from booking import available_slots
        slot = next(iter(available_slots([], ("patricia",))))
        form = {"service": "General checkup", "provider": "any", "slot": slot, "day": slot.split("/")[0]}
        self.assertEqual(self.post("/book", dict(form, clinic="north")).status_code, 400)
        self.assertEqual(self.post("/book", dict(form, day="")).status_code, 400)
        self.assertEqual(self.post("/book", dict(form, day="2099-01-01")).status_code, 400)
        self.assertEqual(self.post("/book", dict(form, service="Bloodwork")).status_code, 400)
        visit = self.post("/book", dict(form, clinic="maple"))
        self.assertEqual(visit.status_code, 302)
        self.assertIn(b"Maple Grove Clinic", self.client.get(visit.location).data)
        other = self.app.test_client()
        self.register("other@example.com", other)
        self.assertEqual(self.post("/book", form, other).status_code, 400)
        lab_slot = next(iter(available_slots([], ("lab",))))
        self.assertEqual(self.post("/book", {"service": "Bloodwork", "provider": "lab", "slot": lab_slot,
                                            "day": lab_slot.split("/")[0]}, other).status_code, 302)
        self.assertEqual(self.client.get("/doctor").location, "/doctor/login")
        doctor = self.app.test_client()
        self.assertEqual(self.post("/doctor/login", {"email": "doctor@example.com",
                         "password": "fictional-doctor-password"}, doctor).location, "/doctor")
        schedule = doctor.get("/doctor").data
        self.assertIn(b"General checkup", schedule)
        self.assertNotIn(b"Bloodwork", schedule)
        self.assertIn(b"General checkup", doctor.get("/doctor", query_string={"date": form["day"]}).data)
        self.assertIn(b"No upcoming visits on this date", doctor.get("/doctor?date=2099-01-01").data)
        self.assertIn(b"what you would like to cover", self.client.get(visit.location).data)
        message_path = visit.location + "/message"
        doctor_path = "/doctor" + visit.location
        self.assertEqual(self.post(message_path, {"message": "What should I bring?"}, other).status_code, 404)
        self.assertEqual(self.post(message_path, {"message": "What should I bring?"}).status_code, 302)
        self.assertIn(b"What should I bring?", doctor.get(doctor_path).data)
        self.assertEqual(self.post(doctor_path, {"action": "instruction", "message": "Bring your appointment confirmation."}, doctor).status_code, 302)
        self.assertEqual(self.post(doctor_path, {"action": "reply", "message": "Please check in at reception."}, doctor).status_code, 302)
        patient_view = self.client.get(visit.location).data
        self.assertIn(b"Bring your appointment confirmation.", patient_view)
        self.assertIn(b"Please check in at reception.", patient_view)
        self.assertEqual(doctor.get(visit.location).location, "/account")
        self.assertEqual(self.post("/logout", client=doctor).status_code, 302)
        self.assertEqual(doctor.get("/doctor").location, "/doctor/login")

    def test_registration_requires_uppercase_number_and_symbol(self):
        for password in ("lol123456", "lowercase123!", "NoNumber!", "NoSymbol123"):
            response = self.post("/register", {"name": "Alex Example", "email": "alex@example.com",
                                               "password": password, "confirm": password})
            self.assertEqual(response.status_code, 400)
        self.assertEqual(self.register().status_code, 302)

    def test_stored_doctors_sign_in_without_environment_credentials(self):
        from booking import available_slots

        self.app.config.update(DOCTOR_EMAIL="", DOCTOR_PASSWORD_HASH=None)
        self.register()
        create_doctor_account(self.path, "patricia", "avery@example.com", "Fictional!234")
        create_doctor_account(self.path, "rivera", "rivera@example.com", "Fictional!234")
        with self.assertRaises(ValueError):
            create_doctor_account(self.path, "quinn", "alex@example.com", "Fictional!234")
        with self.assertRaises(ValueError):
            create_doctor_account(self.path, "patricia", "duplicate@example.com", "Fictional!234")
        self.assertEqual(self.register("avery@example.com", self.app.test_client()).status_code, 400)

        slot = next(iter(available_slots([], ("patricia",))))
        visit = self.post("/book", {"service": "General checkup", "provider": "patricia",
                                   "slot": slot, "day": slot.split("/")[0]}).location
        doctor_path = "/doctor" + visit
        avery = create_app(self.config).test_client()
        credentials = {"email": "AVERY@example.com", "password": "Fictional!234"}
        self.assertEqual(self.post("/login", credentials, avery).status_code, 400)
        self.assertEqual(self.post("/doctor/login", credentials, avery).location, "/doctor")
        self.assertEqual(avery.get(visit).location, "/account")
        self.assertEqual(avery.get(doctor_path).status_code, 200)

        rivera = self.app.test_client()
        credentials["email"] = "rivera@example.com"
        self.assertEqual(self.post("/doctor/login", credentials, rivera).location, "/doctor")
        self.assertEqual(rivera.get(doctor_path).status_code, 404)
        self.assertEqual(self.post(doctor_path, {"action": "reply", "message": "Example"}, rivera).status_code, 404)
        self.assertNotIn(b"General checkup", rivera.get("/doctor").data)

    def test_visit_questions_and_follow_up_are_private_and_visit_specific(self):
        self.register()
        visit = self.visit()
        second = self.visit()
        for kind in ("visit_questions", "follow_up_tasks"):
            path = visit + "/lists/" + kind
            self.assertEqual(self.post(path, {"action": "add", "text": "Fictional companion item"}).status_code, 302)
            item = load_data(self.path)["appointments"][0][kind][0]
            self.assertEqual(self.post(path, {"action": "edit", "item_id": item["id"], "text": "Updated companion item"}).status_code, 302)
            self.assertEqual(self.post(path, {"action": "toggle", "item_id": item["id"]}).status_code, 302)
            self.assertTrue(load_data(self.path)["appointments"][0][kind][0]["done"])
            self.assertIn(b"Updated companion item", self.client.get(visit).data)
            self.assertNotIn(b"Updated companion item", self.client.get(second).data)
            other = self.app.test_client()
            self.register(kind + "@example.com", other)
            self.assertEqual(self.post(path, {"action": "delete", "item_id": item["id"]}, other).status_code, 404)
            self.assertEqual(self.post(path, {"action": "delete", "item_id": item["id"]}).status_code, 302)
            self.assertEqual(load_data(self.path)["appointments"][0][kind], [])

    def test_family_booking_shares_only_selected_profiles_current_preferences(self):
        from booking import available_slots

        self.app.config.update(DOCTOR_EMAIL="doctor@example.com", DOCTOR_PROVIDER="patricia",
                               DOCTOR_PASSWORD_HASH=generate_password_hash("fictional-doctor-password"))
        self.register()
        family = self.post("/profiles", {"name": "Jamie Example"}).location
        profile_id = family.rsplit("/", 1)[-1]
        self.assertEqual(self.post(family, {"language": "French", "instructions": "Written"}).status_code, 302)
        self.post("/profiles/self", {"language": "Spanish"})
        slot = next(iter(available_slots([], ("patricia",))))
        form = {"service": "General checkup", "provider": "patricia", "slot": slot, "profile_id": profile_id,
                "day": slot.split("/")[0]}
        other = self.app.test_client()
        self.register("other@example.com", other)
        self.assertEqual(self.post("/book", form, other).status_code, 400)
        self.assertEqual(other.get(family).status_code, 404)
        visit = self.post("/book", form).location
        self.assertIn(b"Jamie Example", self.client.get(visit).data)
        self.assertIn(b"how you can support them", self.client.get(visit).data)
        doctor = self.app.test_client()
        self.post("/doctor/login", {"email": "doctor@example.com", "password": "fictional-doctor-password"}, doctor)
        doctor_view = doctor.get("/doctor" + visit).data
        self.assertIn(b"French", doctor_view)
        self.assertNotIn(b"Spanish", doctor_view)
        self.post(family, {"language": "English"})
        self.assertIn(b"English", doctor.get("/doctor" + visit).data)


if __name__ == "__main__":
    unittest.main()
