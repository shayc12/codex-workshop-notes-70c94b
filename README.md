# Workshop Notes

With `S3_BUCKET` unset, Flask saves UTF-8 JSON files in `notes/`. When set, it writes to `notes/<id>.json` in that bucket using boto3. The EC2 service uses its instance role and `AWS_DEFAULT_REGION=us-east-1`. The app has no authentication. Keep the workshop server private.

## Run locally

From the repository root with Python 3.12 and venv support installed, run the following on a free port 8080.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/gunicorn --workers 1 --bind 127.0.0.1:8080 app:app
```

Open http://127.0.0.1:8080/ or the forwarded URL with a trailing slash. Enter a title and content and choose **Save note**. A successful form POST to `/notes` returns HTTP 201 and a file key. Blank fields return HTTP 400.

## Check the app

Run `./scripts/check_app.sh` in another terminal. It uses Bash, curl and Python 3 to verify that `GET /health` returns HTTP 200 and JSON status `ok`.

Run `.venv/bin/python scripts/preview_note.py` to print a sample note without writing a file.

Run `.venv/bin/python -m unittest -v test_app` for temporary local storage and mocked S3 checks. No AWS account is required.
