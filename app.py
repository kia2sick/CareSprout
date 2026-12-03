"""CareSprout: patient-owned appointment preparation, using Flask and JSON."""
import os
import re
import secrets
from datetime import date, datetime, timedelta
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from accounts import valid_email, valid_password
from storage import data_lock, load_data, save_data
from booking import CLINICS, PREPARATION, PROVIDER_CLINICS, PROVIDERS, SERVICES, VISIT_GUIDES, available_slots, booking_days, slot_taken


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("CARESPROUT_SECRET_KEY"),
        DATA_FILE=str(Path(app.instance_path) / "data.json"),
        DEBUG=False,
        DOCTOR_EMAIL=os.environ.get("CARESPROUT_DOCTOR_EMAIL", "").strip().lower(),
        DOCTOR_PASSWORD_HASH=os.environ.get("CARESPROUT_DOCTOR_PASSWORD_HASH"),
        DOCTOR_PROVIDER=os.environ.get("CARESPROUT_DOCTOR_PROVIDER", "patricia"),
        MAX_CONTENT_LENGTH=64 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("CARESPROUT_HTTPS") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    )
    if test_config:
        app.config.update(test_config)
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("Set CARESPROUT_SECRET_KEY in your terminal before starting CareSprout.")

    def legacy_doctor():
        """Keep the previous environment-configured account until it is replaced."""
        provider_id = app.config["DOCTOR_PROVIDER"]
        email = app.config["DOCTOR_EMAIL"]
        if not email or not app.config["DOCTOR_PASSWORD_HASH"] or provider_id not in PROVIDERS:
            return None
        for user in g.data["users"]:
            if user.get("provider_id") and (user["provider_id"] == provider_id or user["email"] == email):
                return None
        return provider_id

    @app.before_request
    def prepare_request():
        # check session and see whos logged in
        if request.endpoint == "static":
            return
        data_lock.acquire()
        g.data_locked = True
        try:
            g.data = load_data(app.config["DATA_FILE"])
        except (OSError, ValueError):
            app.logger.exception("Could not read the data file")
            abort(503)
        for visit in g.data["appointments"]:
            if visit.get("provider_id") in PROVIDERS:
                visit["doctor"] = PROVIDERS[visit["provider_id"]]
        g.user = None
        g.doctor = None
        for user in g.data["users"]:
            if user["id"] == session.get("user_id"):
                if user.get("provider_id"):
                    g.doctor = user["provider_id"]
                else:
                    g.user = user
                break
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(32)
        # Check ownership in each record route too; login alone is not enough.
        if not (g.user or g.doctor) and session.get("doctor_email") == app.config["DOCTOR_EMAIL"]:
            g.doctor = legacy_doctor()
        doctor_routes = {"doctor_dashboard", "doctor_visit"}
        if request.endpoint in doctor_routes and not g.doctor:
            return redirect(url_for("doctor_login"))
        public = {"home", "about", "care_space", "account", "register", "login", "team",
                  "doctor_login", "legacy_page", None} | doctor_routes
        if request.endpoint == "logout" and g.doctor:
            public.add("logout")
        if request.endpoint not in public and g.user is None:
            return redirect(url_for("account"))
        if request.method == "POST":
            token = request.form.get("csrf_token", "")
            if not secrets.compare_digest(token.encode(), session["csrf_token"].encode()):
                abort(400, description="This form expired or its security token is missing. Reload the page and try again.")

    @app.teardown_request
    def release_data_lock(error):
        if g.pop("data_locked", False):
            data_lock.release()

    @app.after_request
    def response_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response

    def persist():
        try:
            save_data(app.config["DATA_FILE"], g.data)
        except (OSError, ValueError):
            app.logger.exception("Could not write the data file")
            abort(503)

    def owned_record(collection, record_id):
        for record in g.data[collection]:
            if record["id"] == record_id and record["user_id"] == g.user["id"]:
                return record
        # Do not reveal whether another user's record exists.
        abort(404)

    def start_session(user):
        session.clear()
        session["user_id"] = user["id"]
        session["csrf_token"] = secrets.token_hex(32)
        session.permanent = True

    def today_in_toronto():
        try:
            return datetime.now(ZoneInfo("America/Toronto")).date().isoformat()
        except ZoneInfoNotFoundError:
            return date.today().isoformat()

    def care_profile(owner, profile_id):
        if profile_id == "self":
            return owner
        return next((profile for profile in owner.get("family_profiles", [])
                     if profile["id"] == profile_id), None)

    @app.context_processor
    def profile_labels():
        labels = {"self": "Myself"}
        if g.get("user"):
            for profile in g.user.get("family_profiles", []):
                labels[profile["id"]] = profile["name"]
        return {"profile_labels": labels}

    def show_dashboard(error=None, values=None, edit_question=None, status=200):
        visits = []
        for visit in g.data["appointments"]:
            if visit["user_id"] == g.user["id"]:
                visits.append(visit)
        visits.sort(key=lambda visit: (visit["date"], visit["time"]))
        today = today_in_toronto()
        next_visit = next((visit for visit in visits
                           if not visit["cancelled"] and visit["date"] >= today), None)
        questions = []
        for question in g.data["questions"]:
            if question["user_id"] == g.user["id"]:
                questions.append(question)
        return render_template("patient.html", visits=visits, questions=questions, today=today, next_visit=next_visit,
                               error=error, values=values or {}, edit_question=edit_question), status

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/about")
    def about():
        return render_template("about.html")

    @app.get("/care-space")
    def care_space():
        if g.user:
            return redirect(url_for("patient"))
        if g.doctor:
            return redirect(url_for("doctor_dashboard"))
        return render_template("care_space.html")

    @app.get("/account")
    def account():
        if g.user:
            return redirect(url_for("patient"))
        if g.doctor:
            return redirect(url_for("doctor_dashboard"))
        return render_template("account.html", values={})

    @app.post("/register")
    def register():
        name = " ".join(request.form.get("name", "").split())
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        error = None
        if not 2 <= len(name) <= 80:
            error = "Enter a name with 2 to 80 characters."
        elif not valid_email(email):
            error = "Enter an email address such as alex@example.com."
        elif not valid_password(password):
            error = "Use 8 to 128 characters, with an uppercase letter, a number, and a symbol."
        elif password != request.form.get("confirm", ""):
            error = "The passwords do not match."
        for user in g.data["users"]:
            if user["email"] == email:
                error = "That email is already registered. Try logging in."
        if email == app.config["DOCTOR_EMAIL"] and legacy_doctor():
            error = "That email already belongs to an account."
        if error:
            return render_template("account.html", error=error, values={"name": name, "email": email}), 400
        user = {"id": uuid4().hex, "name": name, "email": email,
                "password_hash": generate_password_hash(password)}
        g.data["users"].append(user)
        persist()
        start_session(user)
        flash("Your Care Space is ready. Choose a visit to start your preparation checklist.")
        return redirect(url_for("patient"))

    @app.post("/login")
    def login():
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(email) <= 254 and 1 <= len(password) <= 128:
            for user in g.data["users"]:
                if not user.get("provider_id") and user["email"] == email and check_password_hash(user["password_hash"], password):
                    start_session(user)
                    return redirect(url_for("patient"))
        return render_template("account.html", error="Email or password is incorrect.", values={"login_email": email[:254]}), 400

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("home"))

    @app.get("/patient")
    def patient():
        return show_dashboard()

    @app.post("/profiles")
    def add_profile():
        name = request.form.get("name", "").strip()
        if not 1 <= len(name) <= 80:
            return render_template("profiles.html", error="Enter a name of 1 to 80 characters.", selected=g.user), 400
        profile = {"id": uuid4().hex, "name": name}
        g.user.setdefault("family_profiles", []).append(profile)
        persist()
        return redirect(url_for("profiles", profile_id=profile["id"]))

    @app.route("/profiles/<profile_id>", methods=["GET", "POST"])
    def profiles(profile_id):
        selected = care_profile(g.user, profile_id)
        if selected is None:
            abort(404)
        if request.method == "POST":
            preferences = {field: request.form.get(field, "").strip()
                           for field in ("language", "accessibility", "instructions")}
            if (len(preferences["language"]) > 80 or len(preferences["accessibility"]) > 500
                    or preferences["instructions"] not in {"", "Written", "Verbal", "Written and verbal"}):
                return render_template("profiles.html", selected=selected, current_id=profile_id,
                                       preferences=preferences, error="Check the preference fields and try again."), 400
            selected["preferences"] = preferences
            persist()
            flash("Care preferences saved.")
            return redirect(url_for("profiles", profile_id=profile_id))
        return render_template("profiles.html", selected=selected, current_id=profile_id,
                               preferences=selected.get("preferences", {}))

    @app.route("/book", methods=["GET", "POST"])
    def book():
        fields = request.form if request.method == "POST" else request.args
        service = fields.get("service", "")
        preference = fields.get("provider", "")
        profile_id = fields.get("profile_id", "self")
        clinic_id = fields.get("clinic", "")
        providers = ()
        for group in SERVICES.values():
            if service in group:
                providers = group[service]
                break
        clinic_options = {PROVIDER_CLINICS[provider] for provider in providers}
        if clinic_id:
            providers = tuple(provider for provider in providers if PROVIDER_CLINICS[provider] == clinic_id)
        valid_preference = preference == "any" or preference in providers
        eligible = providers if preference == "any" else (preference,)
        days = booking_days()
        slots = available_slots(g.data["appointments"], eligible, days) if providers and valid_preference else {}
        open_days = {slot[1] for slot in slots.values()}
        calendar_days = [None] * days[0].weekday() + days
        selected_day = fields.get("day", "")
        day_slots = {key: slot for key, slot in slots.items() if slot[1] == selected_day}
        error = None
        if request.method == "POST":
            selected = day_slots.get(fields.get("slot", ""))
            if selected and care_profile(g.user, profile_id) is not None:
                _, day, time, provider = selected
                clinic = CLINICS[PROVIDER_CLINICS[provider]]
                reminders = ["Confirm the appointment time, location, and arrival instructions.",
                             "Bring your health card or any ID requested by the clinic.", *PREPARATION[service]]
                if profile_id != "self":
                    reminders.append("Confirm with the clinic what the person needs to bring and how you can support them.")
                visit = {
                    "id": uuid4().hex, "user_id": g.user["id"],
                    "profile_id": profile_id,
                    "doctor": PROVIDERS[provider], "provider_id": provider,
                    "service": service, "date": day, "time": time,
                    "location": f"{clinic['name']} · {clinic['address']}", "cancelled": False,
                    "tasks": [{"id": uuid4().hex, "text": text, "done": False} for text in reminders],
                    "notes": "", "follow_up": "",
                }
                g.data["appointments"].append(visit)
                persist()
                flash("Visit saved to your Care Space using the sample schedule. No clinic was contacted.")
                return redirect(url_for("appointment_detail", visit_id=visit["id"]))
            error = ("Choose an available time. If your slot was taken, select another below."
                     if care_profile(g.user, profile_id) else "Choose a care profile from your account.")
        return render_template("booking.html", groups=SERVICES, names=PROVIDERS, guides=VISIT_GUIDES,
                               service=service, providers=providers, preference=preference,
                               clinics=CLINICS, clinic_options=clinic_options, clinic_id=clinic_id,
                               provider_clinics=PROVIDER_CLINICS,
                               valid_preference=valid_preference, slots=slots, error=error,
                               profile_id=profile_id, calendar_days=calendar_days, open_days=open_days, day_slots=day_slots,
                               selected_day=selected_day), 400 if error else 200

    @app.route("/appointments/new", methods=["GET", "POST"])
    def new_appointment():
        values = {}
        if request.method == "POST":
            values, error = appointment_values(request.form)
            profile_id = request.form.get("profile_id", "self")
            values["profile_id"] = profile_id
            if care_profile(g.user, profile_id) is None:
                error = "Choose a care profile from your account."
            if error:
                return render_template("appointment_form.html", values=values, visit=None, error=error), 400
            visit = dict(values, id=uuid4().hex, user_id=g.user["id"], cancelled=False,
                         tasks=[], notes="", follow_up="")
            g.data["appointments"].append(visit)
            persist()
            flash("Appointment recorded. This does not book a visit with your clinic.")
            return redirect(url_for("appointment_detail", visit_id=visit["id"]))
        return render_template("appointment_form.html", values=values, visit=None)

    @app.get("/appointments/<visit_id>")
    def appointment_detail(visit_id):
        visit = owned_record("appointments", visit_id)
        return render_template("appointment.html", visit=visit, values={})

    @app.post("/appointments/<visit_id>/lists/<kind>")
    def update_visit_list(visit_id, kind):
        visit = owned_record("appointments", visit_id)
        if kind not in {"visit_questions", "follow_up_tasks"}:
            abort(404)
        items = visit.setdefault(kind, [])
        action = request.form.get("action")
        text = request.form.get("text", "").strip()
        if action in {"add", "edit"} and not 1 <= len(text) <= 200:
            return render_template("appointment.html", visit=visit, values={},
                                   error="Enter 1 to 200 characters for the list item."), 400
        if action == "add":
            items.append({"id": uuid4().hex, "text": text, "done": False})
        else:
            item = next((item for item in items if item["id"] == request.form.get("item_id")), None)
            if item is None:
                abort(404)
            if action == "edit":
                item["text"] = text
            elif action == "toggle":
                item["done"] = not item["done"]
            elif action == "delete":
                items.remove(item)
            else:
                abort(400)
        persist()
        return redirect(url_for("appointment_detail", visit_id=visit_id, _anchor=kind))

    @app.post("/appointments/<visit_id>/message")
    def patient_message(visit_id):
        visit = owned_record("appointments", visit_id)
        if not visit.get("provider_id"):
            abort(404)
        text = request.form.get("message", "").strip()
        if not 1 <= len(text) <= 1000:
            return render_template("appointment.html", visit=visit, values={},
                                   error="Enter a message with 1 to 1000 characters.", draft=text[:1000]), 400
        visit.setdefault("messages", []).append({"sender": "patient", "text": text})
        persist()
        flash("Message sent in CareSprout.")
        return redirect(url_for("appointment_detail", visit_id=visit_id, _anchor="messages"))

    @app.route("/appointments/<visit_id>/edit", methods=["GET", "POST"])
    def edit_appointment(visit_id):
        visit = owned_record("appointments", visit_id)
        if visit.get("provider_id"):
            abort(404)
        if request.method == "POST":
            values, error = appointment_values(request.form)
            if error:
                return render_template("appointment_form.html", values=values, visit=visit, error=error), 400
            visit.update(values)
            persist()
            flash("Tracker entry updated. Contact your clinic separately to reschedule a real visit.")
            return redirect(url_for("appointment_detail", visit_id=visit_id))
        return render_template("appointment_form.html", values=visit, visit=visit)

    @app.get("/appointments/<visit_id>/cancel")
    def confirm_cancellation(visit_id):
        visit = owned_record("appointments", visit_id)
        if visit["cancelled"]:
            return redirect(url_for("appointment_detail", visit_id=visit_id))
        return render_template("confirm_cancellation.html", visit=visit)

    @app.post("/appointments/<visit_id>/status")
    def appointment_status(visit_id):
        visit = owned_record("appointments", visit_id)
        action = request.form.get("action")
        if action not in {"cancel", "restore"}:
            abort(400)
        if action == "restore" and visit["cancelled"] and visit.get("provider_id"):
            if slot_taken(g.data["appointments"], visit["provider_id"], visit["date"], visit["time"]):
                flash("That time slot has been taken. Choose a new time from the booking page.")
                return redirect(url_for("appointment_detail", visit_id=visit_id))
        visit["cancelled"] = action == "cancel"
        persist()
        if action == "cancel":
            if visit.get("provider_id"):
                flash("Cancelled in CareSprout. The time slot is available again.")
            else:
                flash("Marked cancelled in your tracker. Your clinic was not contacted.")
        else:
            flash("Appointment restored in CareSprout.")
        return redirect(url_for("appointment_detail", visit_id=visit_id))

    @app.post("/appointments/<visit_id>/delete")
    def delete_appointment(visit_id):
        visit = owned_record("appointments", visit_id)
        g.data["appointments"].remove(visit)
        persist()
        flash("Tracker entry and its tasks and notes deleted. Your clinic was not contacted.")
        return redirect(url_for("patient"))

    @app.post("/appointments/<visit_id>/tasks")
    def add_task(visit_id):
        visit = owned_record("appointments", visit_id)
        text = request.form.get("text", "").strip()
        if not 1 <= len(text) <= 200:
            return render_template("appointment.html", visit=visit, values=request.form,
                                   error="Enter a preparation task with 1 to 200 characters."), 400
        visit["tasks"].append({"id": uuid4().hex, "text": text, "done": False})
        persist()
        flash("Preparation task added.")
        return redirect(url_for("appointment_detail", visit_id=visit_id, _anchor="preparation"))

    @app.post("/appointments/<visit_id>/tasks/<task_id>/<action>")
    def change_task(visit_id, task_id, action):
        visit = owned_record("appointments", visit_id)
        if action not in {"toggle", "delete", "edit"}:
            abort(400)
        for task in visit["tasks"]:
            if task["id"] == task_id:
                if action == "toggle":
                    task["done"] = not task["done"]
                elif action == "edit":
                    text = request.form.get("text", "").strip()
                    if not 1 <= len(text) <= 200:
                        return render_template("appointment.html", visit=visit, values={},
                                               error="Enter a preparation task with 1 to 200 characters."), 400
                    task["text"] = text
                    task.pop("added_by_doctor", None)
                    flash("Preparation task updated.")
                else:
                    visit["tasks"].remove(task)
                persist()
                return redirect(url_for("appointment_detail", visit_id=visit_id, _anchor="preparation"))
        abort(404)

    @app.post("/appointments/<visit_id>/notes")
    def save_notes(visit_id):
        visit = owned_record("appointments", visit_id)
        notes = request.form.get("notes", "").strip()
        follow_up = request.form.get("follow_up", "").strip()
        if len(notes) > 2000 or len(follow_up) > 1000:
            return render_template("appointment.html", visit=visit, values=request.form,
                                   error="Limit takeaways to 2000 characters and follow-up tasks to 1000."), 400
        visit["notes"] = notes
        visit["follow_up"] = follow_up
        persist()
        flash("Your personal visit notes have been saved.")
        return redirect(url_for("appointment_detail", visit_id=visit_id, _anchor="notes"))

    @app.post("/questions")
    def add_question():
        text = request.form.get("text", "").strip()
        if not 1 <= len(text) <= 200:
            return show_dashboard(error="Enter a question with 1 to 200 characters.", values=request.form, status=400)
        g.data["questions"].append({"id": uuid4().hex, "user_id": g.user["id"], "text": text, "answered": False})
        persist()
        return redirect(url_for("patient", _anchor="questions"))

    @app.route("/questions/<question_id>/edit", methods=["GET", "POST"])
    def edit_question(question_id):
        question = owned_record("questions", question_id)
        if request.method == "POST":
            text = request.form.get("text", "").strip()
            if not 1 <= len(text) <= 200:
                return show_dashboard(error="Enter a question with 1 to 200 characters.", values=request.form,
                                      edit_question=question, status=400)
            question["text"] = text
            persist()
            return redirect(url_for("patient", _anchor="questions"))
        return show_dashboard(edit_question=question, values={"text": question["text"]})

    @app.post("/questions/<question_id>/<action>")
    def change_question(question_id, action):
        question = owned_record("questions", question_id)
        if action not in {"toggle", "delete"}:
            abort(400)
        if action == "toggle":
            question["answered"] = not question["answered"]
        else:
            g.data["questions"].remove(question)
        persist()
        return redirect(url_for("patient", _anchor="questions"))

    @app.get("/team")
    def team():
        if g.doctor:
            return redirect(url_for("doctor_dashboard"))
        if g.user:
            return redirect(url_for("patient"))
        return render_template("team.html")

    @app.route("/doctor/login", methods=["GET", "POST"])
    def doctor_login():
        if g.doctor:
            return redirect(url_for("doctor_dashboard"))
        if g.user:
            return redirect(url_for("patient"))
        legacy_provider = legacy_doctor()
        doctors = [user for user in g.data["users"] if user.get("provider_id")]
        error = None
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            if 1 <= len(password) <= 128:
                for doctor in doctors:
                    if doctor["email"] == email and check_password_hash(doctor["password_hash"], password):
                        start_session(doctor)
                        return redirect(url_for("doctor_dashboard"))
                if (legacy_provider and email == app.config["DOCTOR_EMAIL"]
                        and check_password_hash(app.config["DOCTOR_PASSWORD_HASH"], password)):
                    session.clear()
                    session["doctor_email"] = email
                    session.permanent = True
                    return redirect(url_for("doctor_dashboard"))
            error = "Email or password is incorrect."
        return render_template("doctor_login.html", error=error), 400 if error else 200

    @app.get("/doctor")
    def doctor_dashboard():
        today = today_in_toronto()
        visits = [visit for visit in g.data["appointments"]
                  if visit.get("provider_id") == g.doctor and not visit["cancelled"]
                  and visit["date"] >= today]
        visits.sort(key=lambda visit: (visit["date"], visit["time"]))
        dates = sorted({visit["date"] for visit in visits})
        selected_date = request.args.get("date", "")
        if selected_date:
            visits = [visit for visit in visits if visit["date"] == selected_date]
        patients = {user["id"]: user for user in g.data["users"] if not user.get("provider_id")}
        names = {}
        awaiting_reply = set()
        for visit in visits:
            profile = care_profile(patients[visit["user_id"]], visit.get("profile_id", "self"))
            names[visit["id"]] = profile["name"] if profile else "Patient"
            messages = visit.get("messages", [])
            if messages and messages[-1]["sender"] == "patient":
                awaiting_reply.add(visit["id"])
        return render_template("doctor.html", provider=PROVIDERS[g.doctor], visits=visits,
                               names=names, awaiting_reply=awaiting_reply, dates=dates,
                               selected_date=selected_date)

    @app.route("/doctor/appointments/<visit_id>", methods=["GET", "POST"])
    def doctor_visit(visit_id):
        for visit in g.data["appointments"]:
            if visit["id"] == visit_id and visit.get("provider_id") == g.doctor:
                break
        else:
            abort(404)
        owner = next(user for user in g.data["users"] if user["id"] == visit["user_id"])
        profile = care_profile(owner, visit.get("profile_id", "self")) or {"name": "Patient"}
        preferences = {}
        if profile and not visit["cancelled"] and visit["date"] >= today_in_toronto():
            preferences = profile.get("preferences", {})
        if request.method == "POST":
            action = request.form.get("action")
            if action not in {"instruction", "reply"}:
                abort(400)
            text = request.form.get("message", "").strip()
            limit = 200 if action == "instruction" else 1000
            if not 1 <= len(text) <= limit:
                return render_template("doctor_visit.html", visit=visit, profile=profile, preferences=preferences,
                                       error=f"Enter text with 1 to {limit} characters.",
                                       draft=text if action == "reply" else "",
                                       instruction_draft=text if action == "instruction" else ""), 400
            if action == "instruction":
                visit["tasks"].append({"id": uuid4().hex, "text": text, "done": False, "added_by_doctor": True})
                anchor = "preparation"
                flash("Instruction added to the patient’s checklist.")
            else:
                visit.setdefault("messages", []).append({"sender": "doctor", "text": text})
                anchor = "messages"
                flash("Reply sent in CareSprout.")
            persist()
            return redirect(url_for("doctor_visit", visit_id=visit_id, _anchor=anchor))
        return render_template("doctor_visit.html", visit=visit, profile=profile, preferences=preferences)

    @app.get("/<page>.html")
    def legacy_page(page):
        routes = {"index": "home", "account": "account", "patient": "patient", "team": "team"}
        if page not in routes:
            abort(404)
        return redirect(url_for(routes[page]))

    @app.errorhandler(400)
    @app.errorhandler(404)
    @app.errorhandler(405)
    @app.errorhandler(413)
    @app.errorhandler(500)
    @app.errorhandler(503)
    def error_page(error):
        messages = {400: "The request could not be accepted. Reload the form and check your inputs.",
                    404: "That page or record is not available to you.", 405: "That action needs a form submission.",
                    413: "That submission is too large. Please shorten your text.",
                    500: "Something went wrong. Please try again later.",
                    503: "Saved data is temporarily unavailable. Please try again later; no data was reset."}
        return render_template("error.html", code=error.code, message=messages[error.code]), error.code

    return app


def appointment_values(form):
    values = {key: form.get(key, "").strip() for key in ("doctor", "date", "time", "location")}
    if not 1 <= len(values["doctor"]) <= 80:
        return values, "Enter a doctor or clinic name with 1 to 80 characters."
    if not 1 <= len(values["location"]) <= 120:
        return values, "Enter a location with 1 to 120 characters."
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", values["date"]):
            raise ValueError()
        visit_date = date.fromisoformat(values["date"])
        if not date(2000, 1, 1) <= visit_date <= date(2100, 12, 31):
            raise ValueError()
        if not re.fullmatch(r"\d{2}:\d{2}", values["time"]):
            raise ValueError()
        datetime.strptime(values["time"], "%H:%M")
    except ValueError:
        return values, "Enter a valid date between 2000 and 2100 and a time such as 10:30."
    return values, None
