# Workshop Notes

With `S3_BUCKET` unset, Flask saves UTF-8 JSON files in `notes/`. When set, it writes to `notes/<id>.json` in that bucket using boto3. The EC2 service uses its instance role and `AWS_DEFAULT_REGION=us-east-1`. The app has no authentication. Keep the workshop server private.

## Run locally

From the repository root with Python 3.10 or 3.12 and venv support installed, run the following on a free port 8080.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/gunicorn --workers 1 --bind localhost:8080 app:app
```

Open http://localhost:8080/ or the forwarded URL with a trailing slash. Enter a title and content and choose **Save note**. A successful form POST to `/notes` returns HTTP 201 and a file key. Blank fields return HTTP 400.

## Check the app

Run `./scripts/check_app.sh` in another terminal. It uses Bash, curl and Python 3 to verify that `GET /health` returns HTTP 200 and JSON status `ok`.

Run `.venv/bin/python scripts/preview_note.py` to print a sample note without writing a file.

Run `.venv/bin/python -m unittest -v test_app` for temporary local storage and mocked S3 checks. No AWS account is required.

## Python compatibility

The Ubuntu 22.04 server runs Python 3.10.12. Keep dependency pins compatible with that interpreter. The app uses python-dateutil 2.9.0.post0 with six 1.17.0 because python-dateutil 4.0.0 requires Python 3.11 or newer. Tests use ExitStack so cleanup also works on Python 3.10. Test changes in a fresh virtual environment before publishing.

## Update the existing EC2 instance

The app, Terraform module, startup template and update script share this repository. For an app change, review and push the tested commit to main, then verify its full SHA against public main. Connect to the existing host using its pinned SSH key. From a clean main checkout, run the following with the reviewed 40-character commit ID.

```bash
cd /opt/notes-app
read -r -p "Reviewed full SHA? " sha
sudo bash scripts/update-app.sh "$sha"
```

The script checks the remote SHA, pulls with `--ff-only`, verifies HEAD, installs requirements, restarts notes-app and checks health. Confirm the deployed SHA and compare the saved S3 objects with the private baselines. App updates do not require Terraform apply or another bootstrap.
