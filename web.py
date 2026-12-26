"""A small local page for dropping in PDFs. Runs on this computer only."""
from __future__ import annotations
import secrets, tempfile
from pathlib import Path
from flask import Flask, redirect, render_template_string, request, send_from_directory
from .report import page, write_batch

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024
RUNS = Path(tempfile.mkdtemp(prefix="addback-"))      # cleared with your temp files, never shared


@app.route("/", methods=["GET", "POST"])
def home():
    error = ""
    if request.method == "POST":
        files = [f for f in request.files.getlist("files") if f.filename]
        try:
            multiple = min(max(float(request.form.get("multiple", 10)), 1), 50)
        except ValueError:
            multiple = 10.0
        run = secrets.token_hex(8)
        box = RUNS / run
        (box / "in").mkdir(parents=True)
        paths = []
        for n, f in enumerate(files):
            safe = "".join(c for c in Path(f.filename).stem if c.isalnum() or c in " -_")[:80] or "deal"
            paths.append(box / "in" / f"{safe}{'' if safe not in [p.stem for p in paths] else f'-{n}'}.pdf")
            f.save(paths[-1])
        result = write_batch(paths, box / "out", multiple)
        if len(paths) == 1 and result["deals"]:
            return redirect(f"/runs/{run}/001/index.html")
        if result["deals"]:
            return redirect(f"/runs/{run}/index.html")
        error = " ".join(f"{f['file']}: {f['reason']}" for f in result["failed"]) or "Choose at least one PDF."
    return render_template_string(page("upload.html"), error=error)


@app.get("/runs/<run>/<path:name>")
def run_file(run, name):
    if not run.isalnum():
        return "Not found", 404
    return send_from_directory(RUNS / run / "out", name)
