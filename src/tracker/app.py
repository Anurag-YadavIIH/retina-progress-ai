"""The tracker's web pages. They are served only to this computer."""

from __future__ import annotations

import secrets
import threading
from datetime import date
from pathlib import Path

from flask import (Flask, abort, flash, redirect, render_template, request,
                   send_from_directory, url_for)

from src.tracker import examples
from src.tracker.chart import chart
from src.tracker.measure import Measurer
from src.tracker.noise import change_between, judge, limit_for, load_limits
from src.tracker.outlines import markings
from src.tracker.store import BadInput, Store, read_date, read_vision

HEADLINES = {
    "too_few": "Two measured visits are needed for a comparison.",
    "within": "No change beyond normal measurement noise.",
    "once": "Changed by more than normal noise, but only at the latest visit.",
    "repeated": "Changed by more than normal noise, at two visits in a row.",
}
PROBLEMS = {
    "no disc": "AutoMorph found no optic disc.", "no cup": "AutoMorph found no cup.",
    "disc too large": "The disc outline is too large to be right.",
    "cup outside disc": "The cup outline is outside the disc.",
    "cup not smaller than disc": "The cup outline is as large as the disc.",
}


def when(visit: dict) -> str:
    if visit["date"]:
        day = date.fromisoformat(visit["date"])
        return f"{day.day} {day:%b %Y}"
    return "First visit" if visit["years"] == 0 else f"{visit['years']:.1f} years later"


def describe(eye: dict, limits: dict) -> dict:
    """Everything the eye page and the report show."""
    visits = eye["visits"]
    usable = [v for v in visits if v["vcdr"] is not None and not v["left_out"]]
    result = judge(usable, limits)
    for visit in visits:
        visit["when"] = when(visit)
        visit["problem_text"] = PROBLEMS.get(visit["problem"], visit["problem"])
        visit["marks"] = markings(visit["disc"], visit["cup"], visit["vcdr"] is not None)
        visit["change"] = visit["limit"] = None
        if usable and visit in usable[1:]:
            visit["change"] = change_between(usable[0]["vcdr"], visit["vcdr"])
            visit["limit"] = limit_for(usable[0]["camera"], visit["camera"], limits)
    band = [(v["years"], v["limit"]) for v in usable[1:]]
    if band:
        band.insert(0, (usable[0]["years"], band[0][1]))
    start = min((v["years"] for v in visits), default=0)
    seen = [v for v in visits if v["vision"] is not None]
    return {
        "eye": eye, "visits": visits, "usable": usable, "result": result,
        "headline": HEADLINES[result.status], "limits": limits,
        "waiting": any(v["state"] == "waiting" for v in visits),
        "ratio_chart": chart([(v["years"] - start, round(v["vcdr"], 2), v["when"]) for v in usable],
                             title="Cup-to-disc ratio", decimals=2, least_span=0.2,
                             band=[(t - start, limit) for t, limit in band]),
        "vision_chart": chart([(v["years"] - start, v["vision"], v["when"]) for v in seen],
                              title=eye["vision_label"], decimals=1, least_span=4),
    }


def create_app(folder: Path, run, setup_problem: str = "", grape: Path | None = None,
               measured: Path | None = None) -> Flask:
    """``run`` measures a list of photos. ``setup_problem`` says why it cannot, if so."""
    app = Flask(__name__)
    app.secret_key = secrets.token_bytes(32)
    app.config["MAX_CONTENT_LENGTH"] = 40 * 1024 * 1024
    store, lock, limits = Store(folder / "eyes"), threading.RLock(), load_limits()
    measurer = Measurer(store, lock, run)
    if not setup_problem:
        measurer.wake.set()                 # load the models, and finish anything left over
    known = examples.prepare(grape, measured, folder / "examples.json") if grape else []

    @app.before_request
    def only_this_computer():
        """Stop other websites from reading or changing anything through the browser."""
        if request.host.rsplit(":", 1)[0] not in ("127.0.0.1", "localhost"):
            abort(403)
        if request.method == "POST":
            origin = request.headers.get("Origin")
            if origin is not None and origin != request.host_url.rstrip("/"):
                abort(403)
            if request.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin":
                abort(403)

    @app.after_request
    def headers(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; form-action 'self'")
        response.headers["X-Content-Type-Options"] = "nosniff"
        if response.mimetype == "text/html":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(KeyError)
    @app.errorhandler(404)
    def missing(_):
        return render_template("message.html", text="That page or eye does not exist."), 404

    @app.errorhandler(413)
    def too_large(_):
        return render_template("message.html", text="That photo is larger than 40 MB."), 413

    @app.get("/")
    def home():
        with lock:
            eyes = [describe(eye, limits) for eye in store.eyes()]
        return render_template("home.html", eyes=eyes, examples=known)

    @app.post("/eyes")
    def new_eye():
        try:
            with lock:
                eye = store.create(request.form.get("name", ""), request.form.get("side", ""))
        except BadInput as error:
            flash(str(error))
            return redirect(url_for("home"))
        return redirect(url_for("show", eye_id=eye["id"]))

    @app.post("/examples")
    def example():
        chosen = next((e for e in known if e["key"] == request.form.get("key")), None)
        if chosen is None:
            abort(404)
        with lock:
            eye_id = examples.open_example(chosen, store, grape, measured)
        return redirect(url_for("show", eye_id=eye_id))

    @app.get("/eyes/<eye_id>")
    def show(eye_id):
        with lock:
            page = describe(store.get(eye_id), limits)
        return render_template("eye.html", **page, setup_problem=setup_problem,
                               today=date.today().isoformat())

    @app.get("/eyes/<eye_id>/report")
    def report(eye_id):
        with lock:
            page = describe(store.get(eye_id), limits)
        return render_template("report.html", **page, today=when(
            {"date": date.today().isoformat()}))

    @app.get("/eyes/<eye_id>/state")
    def state(eye_id):
        with lock:
            visits = store.get(eye_id)["visits"]
        return {"waiting": sum(v["state"] == "waiting" for v in visits)}

    @app.post("/eyes/<eye_id>/visits")
    def add_visit(eye_id):
        back = redirect(url_for("show", eye_id=eye_id))
        photo = request.files.get("photo")
        try:
            if setup_problem:
                raise BadInput("Photos cannot be measured until AutoMorph is set up.")
            if not photo or not photo.filename:
                raise BadInput("Choose a photo.")
            day = read_date(request.form.get("date", ""))
            vision = read_vision(request.form.get("vision", ""))
            with lock:
                if store.get(eye_id)["example"]:
                    raise BadInput("Examples cannot be added to. Start a new eye instead.")
                store.add_visit(eye_id, photo.read(), day=day, vision=vision,
                                camera=request.form.get("camera", ""))
        except BadInput as error:
            flash(str(error))
            return back
        measurer.wake.set()
        return back

    @app.post("/eyes/<eye_id>/visits/<visit_id>/<action>")
    def change_visit(eye_id, visit_id, action):
        with lock:
            if action == "leave-out":
                store.update_visit(eye_id, visit_id, left_out=True)
            elif action == "use":
                store.update_visit(eye_id, visit_id, left_out=False)
            elif action == "retry" and not setup_problem:
                store.update_visit(eye_id, visit_id, state="waiting")
                measurer.wake.set()
            elif action == "delete":
                store.delete_visit(eye_id, visit_id)
            else:
                abort(404)
        return redirect(url_for("show", eye_id=eye_id))

    @app.post("/eyes/<eye_id>/delete")
    def delete_eye(eye_id):
        with lock:
            store.delete_eye(eye_id)
        return redirect(url_for("home"))

    @app.get("/eyes/<eye_id>/<visit_id>.jpg")
    def view(eye_id, visit_id):
        folder = store.path(eye_id).resolve()
        return send_from_directory(folder, f"{visit_id}.view.jpg", max_age=0)

    return app
