# Note Studio

A small local Flask notes app. Notes are saved as UTF-8 JSON files under `notes/`; that directory is intentionally ignored by Git so personal note content is not committed.

## Requirements

- Python 3.12 or newer
- `curl` and `jq` to run the optional health-check script

## Setup

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Run locally

```bash
.venv/bin/gunicorn --bind 0.0.0.0:8080 --workers 2 --access-logfile - --error-logfile - app:app
```

Open `http://127.0.0.1:8080/` (or the training server's port-8080 browser preview). The app provides a notes form, a sidebar listing saved notes, and `GET /health`. It uses local JSON files only; there is no cloud storage, database, or login.

## Health check

```bash
./scripts/check_app.sh
```

The script checks that `http://127.0.0.1:8080/health` returns a successful HTTP response and JSON with `"status":"ok"`.

## Data and deployment note

The `notes/` directory, virtual environment, secrets, Terraform state, real `.tfvars` files, and Terraform plan files are excluded from Git. This is a training/local app, not a production service; it has no authentication or multi-user data isolation.
