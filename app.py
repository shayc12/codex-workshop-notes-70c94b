import json
from pathlib import Path
from uuid import uuid4

from flask import Flask, jsonify, redirect, render_template_string, request

app = Flask(__name__)
app.config["NOTES_DIR"] = Path(__file__).parent / "notes"

INDEX_HTML = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="theme-color" content="#f5f6fa">
    <title>New note · Note Studio</title>
    <style>
      :root {
        color-scheme: light;
        font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        --canvas: #f5f6fa;
        --surface: #fff;
        --soft: #f8f8fc;
        --ink: #202238;
        --muted: #85879a;
        --line: #ececf3;
        --accent: #6258e8;
        --accent-hover: #5147d6;
        --accent-soft: #f0efff;
        --card-shadow: 0 18px 55px rgba(34, 34, 65, .07), 0 2px 8px rgba(34, 34, 65, .03);
      }
      * { box-sizing: border-box; }
      body { min-width: 320px; min-height: 100vh; margin: 0; background: var(--canvas); color: var(--ink); }
      button, input, textarea { font: inherit; }
      .shell { display: grid; grid-template-columns: 248px minmax(0, 1fr); min-height: 100vh; }
      .sidebar { display: flex; flex-direction: column; padding: 28px 18px 20px; border-right: 1px solid var(--line); background: var(--surface); }
      .brand { display: flex; align-items: center; gap: 11px; padding: 0 10px; color: var(--ink); text-decoration: none; }
      .brand-mark { display: grid; width: 36px; height: 36px; place-items: center; border-radius: 12px; background: var(--accent); color: white; box-shadow: 0 5px 12px #6258e83d; }
      .brand-name { font-size: 15px; font-weight: 750; letter-spacing: -.04em; }
      .brand-name span { color: var(--accent); }
      .section-label { margin: 42px 10px 12px; color: #a0a1b0; font-size: 10px; font-weight: 750; letter-spacing: .13em; text-transform: uppercase; }
      .nav-item { display: flex; align-items: center; gap: 12px; min-height: 44px; padding: 0 12px; border-radius: 12px; background: var(--accent-soft); color: var(--accent); font-size: 13px; font-weight: 650; }
      .spacer { flex: 1; min-height: 40px; }
      .storage { padding: 14px; border: 1px solid var(--line); border-radius: 15px; background: var(--soft); }
      .storage-label { margin: 0 0 7px; color: #a0a1b0; font-size: 9px; font-weight: 750; letter-spacing: .12em; text-transform: uppercase; }
      .storage-value { display: flex; align-items: center; gap: 8px; color: #55586d; font-size: 12px; font-weight: 600; }
      .dot { width: 7px; height: 7px; border-radius: 50%; background: #35b87a; box-shadow: 0 0 0 3px #e1f6eb; }
      .main { min-width: 0; padding: 32px clamp(20px, 6vw, 88px) 60px; }
      .topbar { display: flex; justify-content: flex-end; max-width: 1060px; margin: 0 auto; }
      .workspace-pill { display: inline-flex; align-items: center; gap: 8px; padding: 8px 12px; border: 1px solid #e8e8f0; border-radius: 999px; background: #ffffffb8; color: #696b7f; font-size: 11px; font-weight: 650; }
      .workspace-pill svg { color: var(--accent); }
      .content { width: min(100%, 790px); margin: 68px auto 0; }
      .eyebrow { display: flex; align-items: center; gap: 9px; margin-bottom: 15px; color: var(--accent); font-size: 10px; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; }
      .eyebrow::before { width: 22px; height: 1px; background: #a7a1f4; content: ""; }
      h1 { margin: 0; font-size: clamp(30px, 4vw, 42px); font-weight: 720; letter-spacing: -.055em; line-height: 1.12; }
      .intro { margin: 12px 0 30px; color: var(--muted); font-size: 14px; line-height: 1.65; }
      .editor { overflow: hidden; border: 1px solid #e8e8f0e6; border-radius: 22px; background: var(--surface); box-shadow: var(--card-shadow); }
      .card-head { display: flex; align-items: center; justify-content: space-between; min-height: 58px; padding: 0 25px; border-bottom: 1px solid var(--line); }
      .draft { display: inline-flex; align-items: center; gap: 8px; color: #74768b; font-size: 11px; font-weight: 650; }
      .draft-icon { display: grid; width: 24px; height: 24px; place-items: center; border-radius: 8px; background: var(--accent-soft); color: var(--accent); }
      .local-label { color: #a0a1b0; font-size: 10px; font-weight: 600; }
      form { padding: 25px 28px 22px; }
      label { display: block; margin-bottom: 11px; color: #77798d; font-size: 11px; font-weight: 700; letter-spacing: .035em; }
      .title-input { width: 100%; padding: 0 0 22px; border: 0; border-bottom: 1px solid var(--line); outline: 0; background: transparent; color: var(--ink); font-size: clamp(21px, 3vw, 27px); font-weight: 650; letter-spacing: -.035em; }
      .title-input::placeholder { color: #c4c5d0; }
      .title-input:focus { border-bottom-color: var(--accent); }
      .content-field { margin-top: 23px; }
      .content-input { display: block; width: 100%; min-height: 230px; resize: vertical; padding: 0; border: 0; outline: 0; background: transparent; color: #46495e; font-size: 14px; line-height: 1.8; }
      .content-input::placeholder { color: #b2b3c0; }
      .content-input:focus { box-shadow: inset 2px 0 #d9d6ff; padding-left: 12px; }
      .card-footer { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding-top: 19px; border-top: 1px solid var(--line); }
      .hint { display: flex; align-items: center; gap: 8px; color: #9698a9; font-size: 11px; }
      .hint svg { color: #8581e9; }
      .save-button { display: inline-flex; align-items: center; justify-content: center; gap: 9px; min-height: 43px; padding: 0 17px; border: 0; border-radius: 11px; background: var(--accent); color: white; cursor: pointer; font-size: 12px; font-weight: 700; box-shadow: 0 6px 14px #6258e833; transition: background .16s, transform .16s, box-shadow .16s; }
      .save-button:hover { transform: translateY(-1px); background: var(--accent-hover); box-shadow: 0 9px 18px #6258e840; }
      .save-button:focus-visible { outline: 3px solid #c9c5ff; outline-offset: 3px; }
      .saved-banner { margin: 0 0 18px; padding: 12px 15px; border: 1px solid #ccebd9; border-radius: 12px; background: #effaf3; color: #26734b; font-size: 13px; font-weight: 600; }
      .sidebar-notes { min-height: 0; margin-top: 32px; }
      .sidebar-notes-heading { display: flex; align-items: center; justify-content: space-between; margin: 0 4px 11px; }
      .sidebar-notes-heading h2 { margin: 0; color: #77798d; font-size: 10px; font-weight: 750; letter-spacing: .12em; text-transform: uppercase; }
      .note-count { display: grid; min-width: 28px; height: 28px; place-items: center; padding: 0 8px; border-radius: 9px; background: var(--accent-soft); color: var(--accent); font-size: 11px; font-weight: 750; }
      .sidebar-note-list { display: grid; max-height: min(46vh, 380px); gap: 4px; overflow-y: auto; margin: 0 -5px; padding: 0 5px; }
      .sidebar-note { display: flex; align-items: flex-start; gap: 9px; min-width: 0; padding: 9px 8px; border-radius: 11px; color: #62657a; transition: background .15s, color .15s; }
      .sidebar-note:hover, .sidebar-note.selected { background: var(--accent-soft); color: var(--accent); }
      .sidebar-note-icon { flex: 0 0 auto; margin-top: 1px; color: #9899ac; }
      .sidebar-note.selected .sidebar-note-icon, .sidebar-note:hover .sidebar-note-icon { color: var(--accent); }
      .sidebar-note-copy { min-width: 0; }
      .sidebar-note-title { overflow: hidden; margin: 0; font-size: 11px; font-weight: 680; text-overflow: ellipsis; white-space: nowrap; }
      .sidebar-note-preview { display: -webkit-box; overflow: hidden; margin: 4px 0 0; color: #9698a9; font-size: 10px; line-height: 1.4; -webkit-box-orient: vertical; -webkit-line-clamp: 2; }
      .sidebar-empty { padding: 13px 10px; border: 1px dashed #dedee9; border-radius: 11px; color: #9698a9; font-size: 11px; line-height: 1.5; }
      @media (max-width: 760px) {
        .shell { grid-template-columns: 1fr; }
        .sidebar { flex-direction: row; flex-wrap: wrap; align-items: center; justify-content: space-between; padding: 15px 20px; border-right: 0; border-bottom: 1px solid var(--line); }
        .section-label, .nav-item, .spacer { display: none; }
        .brand { order: 1; }
        .storage { order: 2; }
        .sidebar-notes { order: 3; flex: 0 0 100%; margin-top: 14px; padding-top: 13px; border-top: 1px solid var(--line); }
        .sidebar-note-list { display: flex; max-height: none; overflow-x: auto; overflow-y: hidden; padding-bottom: 4px; }
        .sidebar-note { flex: 0 0 190px; border: 1px solid var(--line); background: var(--surface); }
        .sidebar-note.selected { border-color: #d7d3ff; background: var(--accent-soft); }
        .storage { padding: 8px 10px; border-radius: 11px; }
        .storage-label { display: none; }
        .main { padding: 22px 18px 40px; }
        .content { margin-top: 46px; }
      }
      @media (max-width: 480px) {
        .content { margin-top: 36px; }
        .intro { margin-bottom: 22px; }
        .card-head { min-height: 52px; padding: 0 18px; }
        form { padding: 21px 18px 18px; }
        .content-input { min-height: 190px; }
        .card-footer { align-items: stretch; flex-direction: column; }
        .save-button { width: 100%; }
        .sidebar-note { flex-basis: 165px; }
      }
      @media (prefers-reduced-motion: reduce) { *, *::before, *::after { scroll-behavior: auto !important; transition-duration: .01ms !important; } }
    </style>
  </head>
  <body>
    <div class="shell">
      <aside class="sidebar" aria-label="Workspace sidebar">
        <a class="brand" href="/" aria-label="Note Studio home">
          <span class="brand-mark" aria-hidden="true"><svg width="19" height="19" viewBox="0 0 24 24" fill="none"><path d="M7 4.75h7.5L19 9.3v9.95A1.75 1.75 0 0 1 17.25 21h-10.5A1.75 1.75 0 0 1 5 19.25V6.5a1.75 1.75 0 0 1 2-1.75Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M14 5v4.5h4.5M8.5 13h7M8.5 16.5h7" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg></span>
          <span class="brand-name">note<span>studio</span></span>
        </a>
        <p class="section-label">Workspace</p>
        <div class="nav-item" aria-current="page"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 5v14M5 12h14" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>Write a note</div>
        <section class="sidebar-notes" aria-labelledby="my-notes-title">
          <div class="sidebar-notes-heading">
            <h2 id="my-notes-title">My notes</h2>
            <span class="note-count" aria-label="{{ notes|length }} saved notes">{{ notes|length }}</span>
          </div>
          {% if notes %}
          <div class="sidebar-note-list">
            {% for note in notes %}
            <article class="sidebar-note{% if saved_note and note.key == saved_note.key %} selected{% endif %}">
              <svg class="sidebar-note-icon" width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M7 4.75h7.5L19 9.3v9.95A1.75 1.75 0 0 1 17.25 21h-10.5A1.75 1.75 0 0 1 5 19.25V6.5a1.75 1.75 0 0 1 2-1.75Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M9 13h6M9 16.5h6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>
              <div class="sidebar-note-copy"><h3 class="sidebar-note-title">{{ note.title }}</h3><p class="sidebar-note-preview">{{ note.content }}</p></div>
            </article>
            {% endfor %}
          </div>
          {% else %}
          <div class="sidebar-empty">Your saved notes will appear here.</div>
          {% endif %}
        </section>
        <div class="spacer"></div>
        <div class="storage"><p class="storage-label">Storage</p><div class="storage-value"><span class="dot" aria-hidden="true"></span>Local JSON files</div></div>
      </aside>

      <main class="main">
        <div class="topbar"><div class="workspace-pill"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 3.75 14.2 9.8l6.05 2.2-6.05 2.2L12 20.25l-2.2-6.05-6.05-2.2 6.05-2.2L12 3.75Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>Your writing space</div></div>
        <section class="content" aria-labelledby="page-title">
          <div class="eyebrow">A fresh page</div>
          <h1 id="page-title">Make room for a thought.</h1>
          <p class="intro">Capture an idea, a reminder, or anything you want to keep close.</p>
          <section class="editor" aria-label="New note editor">
            <div class="card-head"><span class="draft"><span class="draft-icon" aria-hidden="true"><svg width="13" height="13" viewBox="0 0 24 24" fill="none"><path d="M7 4.75h7.5L19 9.3v9.95A1.75 1.75 0 0 1 17.25 21h-10.5A1.75 1.75 0 0 1 5 19.25V6.5a1.75 1.75 0 0 1 2-1.75Z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M9 13h6M9 16.5h6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg></span>New note</span><span class="local-label">Stored on this server</span></div>
            <form action="notes" method="post">
              <label for="title">NOTE TITLE</label>
              <input class="title-input" id="title" name="title" type="text" placeholder="Give your note a title" required>
              <div class="content-field">
                <label for="content">YOUR THOUGHTS</label>
                <textarea class="content-input" id="content" name="content" rows="9" placeholder="Start writing here..." required></textarea>
              </div>
              <div class="card-footer">
                <span class="hint"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 3.75 19 6.5v5.1c0 4.15-2.85 7.6-7 8.65-4.15-1.05-7-4.5-7-8.65V6.5l7-2.75Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="m9 12 2 2 4-4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>Saved as a file on this server</span>
                <button class="save-button" type="submit">Save note<svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h13m-5-5 5 5-5 5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
              </div>
            </form>
          </section>
          {% if saved_note %}
          <div class="saved-banner" role="status">Note saved — “{{ saved_note.title }}” is now in your notes list.</div>
          {% endif %}
        </section>
      </main>
    </div>
  </body>
</html>
"""


@app.get("/")
def index():
  notes = load_notes()
  saved_key = request.args.get("saved")
  saved_note = next((note for note in notes if note["key"] == saved_key), None)
  return render_template_string(INDEX_HTML, notes=notes, saved_note=saved_note)


def load_notes():
  notes_dir = Path(app.config["NOTES_DIR"])
  if not notes_dir.exists():
    return []

  notes = []
  for note_path in notes_dir.glob("*.json"):
    try:
      data = json.loads(note_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
      continue
    if not isinstance(data, dict):
      continue

    title = data.get("title")
    content = data.get("content")
    if not isinstance(title, str) or not isinstance(content, str):
      continue
    notes.append({"key": note_path.stem, "title": title, "content": content, "updated": note_path.stat().st_mtime})

  return sorted(notes, key=lambda note: note["updated"], reverse=True)


@app.post("/notes")
def save_note():
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    if not title or not content:
        return jsonify(error="title and content are required"), 400

    key = uuid4().hex
    notes_dir = Path(app.config["NOTES_DIR"])
    notes_dir.mkdir(parents=True, exist_ok=True)
    note_path = notes_dir / f"{key}.json"
    with note_path.open("w", encoding="utf-8") as note_file:
        json.dump({"title": title, "content": content}, note_file, ensure_ascii=False)

    if request.accept_mimetypes["text/html"] > request.accept_mimetypes["application/json"]:
      return redirect(f"./?saved={key}", code=303)
    return jsonify(key=key), 201


@app.get("/health")
def health():
    return jsonify(status="ok")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8080)
