import json


def make_note(title, content):
    return {"title": title, "content": content}


note = make_note("First note", "Hello from Codex")
print(json.dumps(note, indent=2))
