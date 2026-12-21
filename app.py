import json
import os
from pathlib import Path
from uuid import uuid4

import boto3
from flask import Flask, jsonify, redirect, render_template_string, request

CATEGORIES = ("general", "work", "personal")

app = Flask(__name__)
app.config["NOTES_DIR"] = Path(app.root_path) / "notes"

INDEX_HTML = """<!doctype html>
<html lang="en">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <meta name="theme-color" content="#f5f6fa">
        <title>New note · Note Studio</title>
        <style>
            :root { color-scheme: light; font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; --canvas:#f5f6fa; --surface:#fff; --soft:#f8f8fc; --ink:#202238; --muted:#85879a; --line:#ececf3; --accent:#6258e8; --accent-hover:#5147d6; --accent-soft:#f0efff; --shadow:0 18px 55px #22224112,0 2px 8px #22224108; }
            * { box-sizing:border-box; }
            body { min-width:320px; min-height:100vh; margin:0; background:var(--canvas); color:var(--ink); }
            button,input,textarea,select { font:inherit; }
            .shell { display:grid; grid-template-columns:248px minmax(0,1fr); min-height:100vh; }
            .sidebar { display:flex; flex-direction:column; padding:28px 18px 20px; border-right:1px solid var(--line); background:var(--surface); }
            .brand { display:flex; align-items:center; gap:11px; padding:0 10px; color:var(--ink); text-decoration:none; }
            .brand-mark { display:grid; width:36px; height:36px; place-items:center; border-radius:12px; background:var(--accent); color:#fff; box-shadow:0 5px 12px #6258e83d; }
            .brand-name { font-size:15px; font-weight:750; letter-spacing:-.04em; }
            .brand-name span { color:var(--accent); }
            .section-label { margin:42px 10px 12px; color:#a0a1b0; font-size:10px; font-weight:750; letter-spacing:.13em; text-transform:uppercase; }
            .nav-item { display:flex; align-items:center; gap:12px; min-height:44px; padding:0 12px; border-radius:12px; background:var(--accent-soft); color:var(--accent); font-size:13px; font-weight:650; }
            .sidebar-notes { min-height:0; margin-top:30px; }
            .notes-heading { display:flex; align-items:center; justify-content:space-between; margin:0 4px 11px; }
            .notes-heading h2 { margin:0; color:#77798d; font-size:10px; font-weight:750; letter-spacing:.12em; text-transform:uppercase; }
            .note-count { display:grid; min-width:26px; height:24px; place-items:center; padding:0 7px; border-radius:8px; background:var(--accent-soft); color:var(--accent); font-size:10px; font-weight:750; }
            .notes-list { display:grid; max-height:min(46vh,380px); gap:4px; overflow-y:auto; margin:0 -5px; padding:0 5px; }
            .note-item { display:flex; align-items:flex-start; gap:9px; min-width:0; padding:9px 8px; border-radius:11px; color:#62657a; }
            .note-item.latest { background:var(--accent-soft); color:var(--accent); }
            .note-icon { flex:0 0 auto; margin-top:1px; color:#9899ac; }
            .note-item.latest .note-icon { color:var(--accent); }
            .note-copy { min-width:0; }
            .note-title { overflow:hidden; margin:0; font-size:11px; font-weight:680; text-overflow:ellipsis; white-space:nowrap; }
            .note-preview { display:-webkit-box; overflow:hidden; margin:4px 0 0; color:#9698a9; font-size:10px; line-height:1.4; -webkit-box-orient:vertical; -webkit-line-clamp:2; }
            .sidebar-empty { padding:13px 10px; border:1px dashed #dedee9; border-radius:11px; color:#9698a9; font-size:11px; line-height:1.5; }
            .spacer { flex:1; min-height:40px; }
            .storage { padding:14px; border:1px solid var(--line); border-radius:15px; background:var(--soft); }
            .storage-label { margin:0 0 7px; color:#a0a1b0; font-size:9px; font-weight:750; letter-spacing:.12em; text-transform:uppercase; }
            .storage-value { display:flex; align-items:center; gap:8px; color:#55586d; font-size:12px; font-weight:600; }
            .dot { width:7px; height:7px; border-radius:50%; background:#35b87a; box-shadow:0 0 0 3px #e1f6eb; }
            .main { min-width:0; padding:32px clamp(20px,6vw,88px) 60px; }
            .topbar { display:flex; justify-content:flex-end; max-width:1060px; margin:0 auto; }
            .workspace-pill { padding:8px 12px; border:1px solid #e8e8f0; border-radius:999px; background:#ffffffb8; color:#696b7f; font-size:11px; font-weight:650; }
            .content { width:min(100%,790px); margin:68px auto 0; }
            .eyebrow { display:flex; align-items:center; gap:9px; margin-bottom:15px; color:var(--accent); font-size:10px; font-weight:800; letter-spacing:.14em; text-transform:uppercase; }
            .eyebrow::before { width:22px; height:1px; background:#a7a1f4; content:""; }
            h1 { margin:0; font-size:clamp(30px,4vw,42px); font-weight:720; letter-spacing:-.055em; line-height:1.12; }
            .intro { margin:12px 0 30px; color:var(--muted); font-size:14px; line-height:1.65; }
            .editor { overflow:hidden; border:1px solid #e8e8f0e6; border-radius:22px; background:var(--surface); box-shadow:var(--shadow); }
            .card-head { display:flex; align-items:center; justify-content:space-between; min-height:58px; padding:0 25px; border-bottom:1px solid var(--line); }
            .draft { color:#74768b; font-size:11px; font-weight:650; }
            .local-label { color:#a0a1b0; font-size:10px; font-weight:600; }
            form { padding:25px 28px 22px; }
            label { display:block; margin-bottom:11px; color:#77798d; font-size:11px; font-weight:700; letter-spacing:.035em; }
            .title-input { width:100%; padding:0 0 20px; border:0; border-bottom:1px solid var(--line); outline:0; background:transparent; color:var(--ink); font-size:clamp(21px,3vw,27px); font-weight:650; letter-spacing:-.035em; }
            .title-input::placeholder,.content-input::placeholder { color:#b9bac7; }
            .title-input:focus { border-bottom-color:var(--accent); }
            .content-field { margin-top:22px; }
            .content-input { display:block; width:100%; min-height:190px; resize:vertical; padding:0; border:0; outline:0; background:transparent; color:#46495e; font-size:14px; line-height:1.8; }
            .category-field { max-width:250px; margin-top:16px; }
            .category-select { width:100%; min-height:40px; padding:0 12px; border:1px solid var(--line); border-radius:10px; background:#fff; color:#46495e; font-size:12px; }
            .card-footer { display:flex; align-items:center; justify-content:space-between; gap:16px; padding-top:19px; border-top:1px solid var(--line); }
            .hint { color:#9698a9; font-size:11px; }
            .save-button { display:inline-flex; align-items:center; justify-content:center; min-height:43px; padding:0 17px; border:0; border-radius:11px; background:var(--accent); color:#fff; cursor:pointer; font-size:12px; font-weight:700; box-shadow:0 6px 14px #6258e833; transition:background .16s,transform .16s; }
            .save-button:hover { transform:translateY(-1px); background:var(--accent-hover); }
            .save-button:focus-visible { outline:3px solid #c9c5ff; outline-offset:3px; }
            .saved-banner { margin:0 0 18px; padding:12px 15px; border:1px solid #ccebd9; border-radius:12px; background:#effaf3; color:#26734b; font-size:13px; font-weight:600; }
            @media(max-width:760px) { .shell{grid-template-columns:1fr}.sidebar{flex-direction:row;flex-wrap:wrap;align-items:center;justify-content:space-between;padding:15px 20px;border-right:0;border-bottom:1px solid var(--line)}.section-label,.nav-item,.spacer{display:none}.brand{order:1}.storage{order:2}.sidebar-notes{order:3;flex:0 0 100%;margin-top:14px;padding-top:13px;border-top:1px solid var(--line)}.notes-list{display:flex;max-height:none;overflow-x:auto;overflow-y:hidden;padding-bottom:4px}.note-item{flex:0 0 190px;border:1px solid var(--line);background:#fff}.note-item.latest{border-color:#d7d3ff;background:var(--accent-soft)}.storage{padding:8px 10px;border-radius:11px}.storage-label{display:none}.main{padding:22px 18px 40px}.content{margin-top:44px} }
            @media(max-width:480px) { .content{margin-top:34px}.intro{margin-bottom:22px}.card-head{min-height:52px;padding:0 18px}form{padding:21px 18px 18px}.content-input{min-height:170px}.card-footer{align-items:stretch;flex-direction:column}.save-button{width:100%}.note-item{flex-basis:165px} }
            @media(prefers-reduced-motion:reduce) { *,*::before,*::after{scroll-behavior:auto!important;transition-duration:.01ms!important} }
        </style>
    </head>
    <body>
        <div class="shell">
            <aside class="sidebar" aria-label="Workspace sidebar">
                <a class="brand" href="/" aria-label="Note Studio home"><span class="brand-mark" aria-hidden="true">N</span><span class="brand-name">note<span>studio</span></span></a>
                <p class="section-label">Workspace</p>
                <div class="nav-item" aria-current="page">＋&nbsp; Write a note</div>
                <section class="sidebar-notes" aria-labelledby="my-notes-title">
                    <div class="notes-heading"><h2 id="my-notes-title">My notes</h2><span class="note-count" aria-label="{{ notes|length }} saved notes">{{ notes|length }}</span></div>
                    {% if notes %}<div class="notes-list">{% for note in notes %}
                    <article class="note-item{% if note.key == saved_key %} latest{% endif %}"><svg class="note-icon" width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M7 4.75h7.5L19 9.3v9.95A1.75 1.75 0 0 1 17.25 21h-10.5A1.75 1.75 0 0 1 5 19.25V6.5a1.75 1.75 0 0 1 2-1.75Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M9 13h6M9 16.5h6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg><div class="note-copy"><h3 class="note-title">{{ note.title }}</h3><p class="note-preview">{{ note.content }}</p></div></article>
                    {% endfor %}</div>{% elif s3_enabled %}<div class="sidebar-empty">Notes are stored in S3. The app role is write-only, so remote notes aren’t listed here.</div>{% else %}<div class="sidebar-empty">Your saved notes will appear here.</div>{% endif %}
            </section>
            <div class="spacer"></div><div class="storage"><p class="storage-label">Storage</p><div class="storage-value"><span class="dot" aria-hidden="true"></span>{{ "Amazon S3" if s3_enabled else "Local JSON files" }}</div></div>
            </aside>
            <main class="main"><div class="topbar"><div class="workspace-pill">Your writing space</div></div>
                <section class="content" aria-labelledby="page-title">
                    <div class="eyebrow">A fresh page</div><h1 id="page-title">Make room for a thought.</h1><p class="intro">Capture an idea, a reminder, or anything you want to keep close.</p>
                    <section class="editor" aria-label="New note editor"><div class="card-head"><span class="draft">New note</span><span class="local-label">Stored {{ "in your S3 bucket" if s3_enabled else "on this server" }}</span></div>
                        <form action="notes" method="post">
                            <label for="title">NOTE TITLE</label><input class="title-input" id="title" name="title" type="text" placeholder="Give your note a title" required>
                            <div class="content-field"><label for="content">YOUR THOUGHTS</label><textarea class="content-input" id="content" name="content" rows="8" placeholder="Start writing here..." required></textarea></div>
                            <div class="category-field"><label for="category">CATEGORY</label><select class="category-select" id="category" name="category">{% for category in categories %}<option value="{{ category }}">{{ category|title }}</option>{% endfor %}</select></div>
                            <div class="card-footer"><span class="hint">Saved as a private note</span><button class="save-button" type="submit">Save note&nbsp; →</button></div>
                        </form>
                    </section>
                    {% if saved_key %}<div class="saved-banner" role="status">Note saved successfully.</div>{% endif %}
                </section>
            </main>
        </div>
    </body>
</html>"""


def load_local_notes():
        if os.getenv("S3_BUCKET"):
                return []

        directory = Path(app.config["NOTES_DIR"])
        if not directory.exists():
                return []

        notes = []
        for path in directory.glob("*.json"):
                try:
                        note = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                        continue
                if isinstance(note, dict) and isinstance(note.get("title"), str) and isinstance(note.get("content"), str):
                        notes.append({"key": f"notes/{path.name}", "title": note["title"], "content": note["content"]})
        return sorted(notes, key=lambda note: (Path(app.config["NOTES_DIR"]) / note["key"].removeprefix("notes/")).stat().st_mtime, reverse=True)


@app.get("/")
def index():
        saved_id = request.args.get("saved", "")
        saved_key = f"notes/{saved_id}.json" if saved_id else ""
        return render_template_string(
                INDEX_HTML,
                categories=CATEGORIES,
                notes=load_local_notes(),
                saved_key=saved_key,
                s3_enabled=bool(os.getenv("S3_BUCKET")),
        )


@app.post("/notes")
def save_note():
        title = request.form.get("title", "")
        content = request.form.get("content", "")
        if not title.strip() or not content.strip():
                return jsonify(error="Title and content are required"), 400

        categories = request.form.getlist("category") or ["general"]
        if len(categories) != 1 or categories[0] not in CATEGORIES:
                return jsonify(error="Invalid category"), 400
        category = categories[0]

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

        if request.accept_mimetypes["text/html"] > request.accept_mimetypes["application/json"]:
                return redirect(f"./?saved={filename[:-5]}", code=303)
        return jsonify(key=key), 201


@app.get("/health")
def health():
        return jsonify(status="ok")


if __name__ == "__main__":
        app.run(host="127.0.0.1", port=8080)
