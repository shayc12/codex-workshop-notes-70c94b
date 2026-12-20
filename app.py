import json
import os
from pathlib import Path
from uuid import uuid4

import boto3
from flask import Flask, render_template_string, request

CATEGORIES = ("general", "work", "personal")

app = Flask(__name__)
app.config["NOTES_DIR"] = Path(app.root_path) / "notes"


@app.get("/")
def index():
    return render_template_string("""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>Notes</title>
<h1>New note</h1>
<form method="post" action="notes">
  <p><label>Title <input name="title" required></label></p>
  <p><label>Content <textarea name="content" required></textarea></label></p>
  <p><label>Category
    <select name="category">
      {% for category in categories %}
      <option value="{{ category }}">{{ category }}</option>
      {% endfor %}
    </select>
  </label></p>
  <button type="submit">Save note</button>
</form>
</html>""", categories=CATEGORIES)


@app.post("/notes")
def save_note():
    title = request.form.get("title", "")
    content = request.form.get("content", "")
    if not title.strip() or not content.strip():
        return {"error": "Title and content are required"}, 400

    category = request.form.get("category", "general")
    if category not in CATEGORIES:
        return {"error": "Invalid category"}, 400

    note = {"title": title, "content": content, "category": category}
    filename = f"{uuid4().hex}.json"
    key = f"notes/{filename}"
    body = json.dumps(note, ensure_ascii=False, indent=2).encode("utf-8")
    bucket = os.getenv("S3_BUCKET")
    if bucket:
        boto3.client("s3").put_object(
            Bucket=bucket, Key=key, Body=body, ContentType="application/json"
        )
    else:
        directory = Path(app.config["NOTES_DIR"])
        directory.mkdir(parents=True, exist_ok=True)
        with (directory / filename).open("xb") as file:
            file.write(body)
    return {"key": key}, 201


@app.get("/health")
def health():
    return {"status": "ok"}
