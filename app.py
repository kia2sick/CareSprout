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

from storage import data_lock, load_data, save_data


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("CARESPROUT_SECRET_KEY"),
        DATA_FILE=str(Path(app.instance_path) / "data.json"),
        DEBUG=False,
        MAX_CONTENT_LENGTH=64 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("CARESPROUT_HTTPS") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    )
    if test_config:
        app.config.update(test_config)
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("Set CARESPROUT_SECRET_KEY before starting CareSprout. See README.txt.")

    @app.before_request
    def prepare_request():
        # Static files do not need a session or a data-file read.
        if request.endpoint == "static":
            return
        data_lock.acquire()
        g.data_locked = True
        try:
            g.data = load_data(app.config["DATA_FILE"])
        except (OSError, ValueError):
            app.logger.exception("Could not read the data file")
            abort(503)
        g.user = None
        for user in g.data["users"]:
            if user["id"] == session.get("user_id"):
                g.user = user
                break
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(32)
        # Check ownership in each record route too; login alone is not enough.
        public = {"home", "account", "register", "login", "team", "legacy_page", None}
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

    def show_dashboard(error=None, values=None, edit_question=None, status=200):
        visits = []
        for visit in g.data["appointments"]:
            if visit["user_id"] == g.user["id"]:
                visits.append(visit)
        visits.sort(key=lambda visit: (visit["date"], visit["time"]))
        questions = []
        for question in g.data["questions"]:
            if question["user_id"] == g.user["id"]:
                questions.append(question)
        try:
            today = datetime.now(ZoneInfo("America/Toronto")).date().isoformat()
        except ZoneInfoNotFoundError:
            today = date.today().isoformat()
        return render_template("patient.html", visits=visits, questions=questions, today=today,
                               error=error, values=values or {}, edit_question=edit_question), status

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/account")
    def account():
        if g.user:
            return redirect(url_for("patient"))
        return render_template("account.html", values={})

    @app.post("/register")
    def register():
        name = " ".join(request.form.get("name", "").split())
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        error = None
        if not 2 <= len(name) <= 80:
            error = "Enter a name with 2 to 80 characters."
        elif len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            error = "Enter an email address such as alex@example.com."
        elif not 8 <= len(password) <= 128 or not password.strip():
            error = "Use a password with 8 to 128 characters, including a non-space character."
        elif password != request.form.get("confirm", ""):
            error = "The passwords do not match."
        for user in g.data["users"]:
            if user["email"] == email:
                error = "That email is already registered. Try logging in."
        if error:
            return render_template("account.html", error=error, values={"name": name, "email": email}), 400
        user = {"id": uuid4().hex, "name": name, "email": email,
                "password_hash": generate_password_hash(password)}
        g.data["users"].append(user)
        persist()
        start_session(user)
        flash("Your account is ready. Start by recording an appointment.")
        return redirect(url_for("patient"))

    @app.post("/login")
    def login():
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(email) <= 254 and 1 <= len(password) <= 128:
            for user in g.data["users"]:
                if user["email"] == email and check_password_hash(user["password_hash"], password):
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

    @app.route("/appointments/new", methods=["GET", "POST"])
    def new_appointment():
        values = {}
        if request.method == "POST":
            values, error = appointment_values(request.form)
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

    @app.route("/appointments/<visit_id>/edit", methods=["GET", "POST"])
    def edit_appointment(visit_id):
        visit = owned_record("appointments", visit_id)
        if request.method == "POST":
            values, error = appointment_values(request.form)
            if error:
                return render_template("appointment_form.html", values=values, visit=visit, error=error), 400
            visit.update(values)
            persist()
            flash("Tracker entry updated. Contact your clinic separately to reschedule a real visit.")
            return redirect(url_for("appointment_detail", visit_id=visit_id))
        return render_template("appointment_form.html", values=visit, visit=visit)

    @app.post("/appointments/<visit_id>/status")
    def appointment_status(visit_id):
        visit = owned_record("appointments", visit_id)
        action = request.form.get("action")
        if action not in {"cancel", "restore"}:
            abort(400)
        visit["cancelled"] = action == "cancel"
        persist()
        flash("Tracker status updated. This does not cancel or restore an appointment at your clinic.")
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
        if action not in {"toggle", "delete"}:
            abort(400)
        for task in visit["tasks"]:
            if task["id"] == task_id:
                if action == "toggle":
                    task["done"] = not task["done"]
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
        return render_template("team.html")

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
