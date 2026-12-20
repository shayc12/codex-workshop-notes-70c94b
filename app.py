import json
from pathlib import Path
from uuid import uuid4

from flask import Flask, request

app = Flask(__name__)
app.config["NOTES_DIR"] = Path(app.root_path) / "notes"


@app.get("/")
def index():
    return """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>Notes</title>
<h1>New note</h1>
<form method="post" action="notes">
  <p><label>Title <input name="title" required></label></p>
  <p><label>Content <textarea name="content" required></textarea></label></p>
  <button type="submit">Save note</button>
</form>
</html>"""


@app.post("/notes")
def save_note():
    title = request.form.get("title", "")
    content = request.form.get("content", "")
    if not title.strip() or not content.strip():
        return {"error": "Title and content are required"}, 400

    note = {"title": title, "content": content}
    directory = Path(app.config["NOTES_DIR"])
    directory.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}.json"
    with (directory / filename).open("x", encoding="utf-8") as file:
        json.dump(note, file, ensure_ascii=False, indent=2)
    return {"key": f"notes/{filename}"}, 201


@app.get("/health")
def health():
    return {"status": "ok"}
