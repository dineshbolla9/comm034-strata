"""Strata HTTP routes. No state on the Flask worker in Azure."""
from flask import Flask, request, render_template
from pathlib import Path
from werkzeug.utils import secure_filename
from threading import Event, Thread
from os import getenv

from indexer import Memory, process
from survey import read_survey, publish

LIMIT = 128 * 1024
OPTIONS = {"terms","starts","lengths"}


def app_for(store):
    app = Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=5*LIMIT+16384, MAX_FORM_PARTS=12)

    @app.after_request
    def secure(res):
        res.headers.update({"Cache-Control":"no-store","X-Content-Type-Options":"nosniff",
            "Content-Security-Policy":"default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"})
        return res

    @app.errorhandler(413)
    def overflow(_):
        return {"error":"The maximum size is 128 KiB per note."},413

    @app.get("/")
    @app.get("/survey")
    def index():
        return render_template("field.html", survey=request.path=="/survey")

    @app.get("/health")
    def health():
        return dict(backend=type(store).__name__, schedule=getenv("STRATA_CRON","local"),
                    build=getenv("STRATA_BUILD","local"))

    @app.get("/examples")
    def examples():
        root = Path(app.root_path)/"notes"
        return [dict(name=f"{n}.txt", contents=(root/f"{n}.txt").read_text(encoding="utf8"))
                for n in ("Basalt","Slate","Chalk")]

    @app.post("/read")
    def read():
        views = set(request.form.getlist("view"))
        files = request.files.getlist("note")
        if not views or not views <= OPTIONS or not 1 <= len(files) <= 5:
            return {"error":"Submit one to five notes and choose at least one analysis."},400
        docs = []
        for file in files:
            title = secure_filename(file.filename or "")
            if not title.lower().endswith(".txt"):
                return {"error":"Choose plain .txt files."},400
            raw = file.stream.read(LIMIT+1)
            if len(raw) > LIMIT:
                return overflow(None)
            docs.append((title[:-4][:76]+".txt",raw))
        result = process(store,docs,views)
        if all("error" in r for r in result["items"]):
            return {**result,"error":result["items"][0]["error"]},422
        return result

    @app.get("/report")
    def report():
        return read_survey(store)

    @app.post("/refresh")
    def refresh():
        if request.get_json(silent=True)!={"refresh":True}:
            return {"error":"Use the refresh control."},400
        try:
            return {"imported":publish(store,"Manual")}
        except (RuntimeError,TimeoutError):
            return {"error":"Survey unchanged. Try again later."},409
    return app


def repeating(store, interval=28800):
    stop = Event()
    def loop():
        while not stop.wait(max(interval,10)):
            publish(store,"Local timer")
    Thread(target=loop, daemon=True).start()
    return stop


if __name__ == "__main__":
    box = Memory()
    repeating(box, int(getenv("STRATA_SECONDS","28800")))
    app_for(box).run(port=5083, threaded=True)
