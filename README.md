# Workshop Notes

This Flask app uses a responsive Note Studio editor with a **My notes** sidebar. It saves UTF-8 JSON under `notes/<id>.json`. With `S3_BUCKET` unset it writes locally and lists those saved notes in the sidebar. On EC2 it uses boto3 and the instance role; the deployment role is write-only, so remotely stored S3 notes are not listed. The app has no login or TLS. Restrict access and use synthetic data only.

## Run locally

From the repository root, use Python 3.10 or 3.12 with venv support and a free port 8080.

```bash
unset S3_BUCKET
python3 --version
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -m unittest -v test_app
.venv/bin/gunicorn --workers 1 --bind localhost:8080 app:app
```

Open http://localhost:8080/ or the forwarded URL with a trailing slash. Enter a title and content, choose general, work or personal, and select **Save note**. Browser form submissions return to the editor and show the saved note in **My notes** when using local storage. API clients that request JSON receive HTTP 201 and a key. An omitted category defaults to general. A repeated or invalid category or blank title or content returns 400.

Run `./scripts/check_app.sh` from a second terminal. It expects HTTP 200 and JSON status `ok` from `/health`. The unit tests use temporary local storage and a mocked boto3 client (`jblabs-mock`) for S3 calls. They verify the request arguments and UTF-8 JSON payload, but do not contact AWS or prove a live bucket write.

## Prepare a first deployment

Skip this section for an existing deployment. Keep a private deployment directory outside Git for inputs, plans, SSH material and verification records. Keep the original Terraform working directory and its local state for the life of the lab. Never publish credentials, key files, state, plans, real variable files or saved notes. Commit the provider lock file.

Use Git, GitHub CLI, AWS CLI v2, Terraform >= 1.6 and < 2, Bash, curl and OpenSSH. Configure the learner CLI and Terraform to use the same current temporary lab session. Set `AWS_SHARED_CREDENTIALS_FILE` to the protected session file in your shell and clear conflicting profiles and credential variables. Keep credentials out of commands, logs and Git. Refresh expired sessions through the lab portal.

```bash
export AWS_DEFAULT_REGION=us-east-1 AWS_REGION=us-east-1
umask 077
aws --version
terraform version
git --version
python3 --version
aws sts get-caller-identity --query Account --output text
gh api user --jq .login
git remote get-url origin
git rev-parse HEAD
git ls-remote origin refs/heads/main
aws ec2 describe-images --image-ids ami-033ea4ff4a9c726dc --query 'Images[].[State,Architecture,Name,OwnerId]'
aws ec2 describe-instance-type-offerings --location-type availability-zone --filters Name=instance-type,Values=t3.micro --query 'InstanceTypeOfferings[].Location'
```

Verify the lab account, publishing identity, public origin and reviewed main SHA before proceeding. Check the AMI in `infra/main.tf` is available in this region. Set `LAB_DIR` to an absolute private directory path. Supply these inputs in `$LAB_DIR/lab.tfvars`.

| Input | Value |
|---|---|
| `availability_zone` | Explicit available zone offering t3.micro |
| `bucket_name` | New globally unique private bucket name beginning with `jblabs-` |
| `student_ceiling_arn` | Existing StudentCeiling policy ARN in the verified lab account |
| `ssh_public_key_path` | Absolute path to a dedicated OpenSSH public key. Keep the private key outside Git and Terraform |
| `access_cidrs` | Object with `app` for TCP 8080 and `ssh` for TCP 22. Use the approved training host public egress /32 for each |
| `repo_url` | Defaults to this public repository. Use anonymous HTTPS only |

Use a mode 0600 credentials file with the temporary access key, secret and session token. Keep it outside the checkout. For example, the following input shapes use documentation addresses and a placeholder account. Replace both addresses, the account, path and bucket suffix before planning. Confirm the boundary ARN with the instructor, including any policy path.

```hcl
availability_zone   = "us-east-1a"
bucket_name         = "jblabs-replace-with-unique-lab-id"
student_ceiling_arn = "arn:aws:iam::123456789012:policy/StudentCeiling"
ssh_public_key_path = "/home/learner/.ssh/notes.pub"
access_cidrs        = { app = "192.0.2.10/32", ssh = "192.0.2.11/32" }
```

StudentCeiling limits the EC2 role. The role trusts EC2 and grants only `s3:PutObject` to this bucket's `notes/*`. The learner CLI performs readback. Never give the instance learner credentials or change the boundary.

### One-time Terraform flow

Run from the deployment checkout. Use a private shell with `umask 077`. Keep the same account, region and workspace throughout.

```bash
cd infra
terraform init -lockfile=readonly
terraform fmt -check
terraform validate
terraform plan -var-file="$LAB_DIR/lab.tfvars" -out="$LAB_DIR/initial.tfplan"
terraform show "$LAB_DIR/initial.tfplan"
```

Expect 12 additions and zero changes or deletions for a new lab. Check the network, both ingress rules, key registration, role boundary, scoped policy, one EC2 instance and one `terraform_data` bucket helper. The helper uses AWS CLI ownership checks and refuses to adopt an existing bucket. Stop on any unexpected result. Only after explicit deployment approval run `terraform apply "$LAB_DIR/initial.tfplan"` once. If it fails, inspect state and AWS before retrying.

Save the instance ID from `terraform state show aws_instance.app`, the bucket name, the public address from `terraform output -raw public_ip` and the app URL privately. Confirm them against AWS. At boot, cloud-init installs Git, Python and venv, clones public main anonymously into `/opt/notes-app` as notesapp, and installs requirements. The notes-app systemd unit runs Gunicorn on port 8080 with debug off, `S3_BUCKET` and `AWS_DEFAULT_REGION`. Verify and pin the SSH host key before connecting. Check `cloud-init status --wait`, `systemctl is-active notes-app` and the actual checkout SHA.

## Update the same EC2

Use Git for every subsequent release. Keep the original infrastructure state, instance and bucket. A new checkout with empty Terraform state can create a second lab.

### Publish and check identity

From the repository root, stage only reviewed files. Inspect the staged diff for credentials, private keys and user data before committing. Confirm that origin points to this repository and the working branch is main. After committing, run these checks in Bash with the learner session. Set `INSTANCE_ID`, `BUCKET`, `EXPECTED_ACCOUNT` and `SSH_KEY` from your private deployment record. Use the original private key path for `SSH_KEY`.

```bash
set -euo pipefail
export AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1
repo=https://github.com/shayc12/codex-workshop-notes-70c94b.git
[[ $(git remote get-url --push origin) == "$repo" ]]
[[ $(git branch --show-current) == main ]]
git status --short
.venv/bin/python -m unittest -v test_app
git push origin HEAD:main
sha=$(git rev-parse HEAD)
[[ $(git ls-remote "$repo" refs/heads/main | cut -f1) == "$sha" ]]
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
[[ $ACCOUNT == "$EXPECTED_ACCOUNT" ]]
aws s3api head-bucket --bucket "$BUCKET" --expected-bucket-owner "$ACCOUNT"
IP=$(aws ec2 describe-instances --instance-ids "$INSTANCE_ID" --filters Name=instance-state-name,Values=running --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)
[[ -n $IP && $IP != None ]]
echo "$INSTANCE_ID $BUCKET http://$IP:8080 $sha"
ssh -o StrictHostKeyChecking=yes -i "$SSH_KEY" "ubuntu@$IP"
```

### Deploy on the original instance

Run this block in the Ubuntu SSH session. Enter the instance ID and full SHA printed above. The service working directory identifies the checkout. Earlier installations use `/opt/notes` and current bootstraps use `/opt/notes-app`. Fetch the reviewed updater first so an older checkout can upgrade safely.

```bash
set -euo pipefail
read -rp "Expected instance ID? " expected
read -rp "Reviewed full main SHA? " sha
[[ $(cat /var/lib/cloud/data/instance-id) == "$expected" && $sha =~ ^[0-9a-f]{40}$ ]]
sudo cloud-init status --wait
appdir=$(systemctl show notes-app -p WorkingDirectory --value)
[[ $appdir == /opt/notes || $appdir == /opt/notes-app ]]
cd "$appdir"
appgit() { sudo -u notesapp env GIT_TERMINAL_PROMPT=0 git -c credential.helper= "$@"; }
[[ $(appgit remote get-url origin) == https://github.com/shayc12/codex-workshop-notes-70c94b.git ]]
[[ $(appgit branch --show-current) == main ]]
dirty=$(appgit status --porcelain --untracked-files=all)
[[ -z $dirty ]]
appgit fetch origin main
[[ $(appgit rev-parse FETCH_HEAD) == "$sha" ]]
appgit merge-base --is-ancestor HEAD "$sha"
appgit show "$sha:scripts/update-app.sh" | sudo bash -s -- "$sha"
[[ $(appgit rev-parse HEAD) == "$sha" ]]
appgit log -1 --format=%H
systemctl is-active notes-app
./scripts/check_app.sh
```

The updater checks public main, uses `git pull --ff-only`, verifies HEAD, installs requirements into the existing virtual environment, restarts Gunicorn via systemd and checks health. Stop on a dirty checkout or SHA mismatch. For startup or health failures inspect `sudo journalctl -u notes-app -n 50` and cloud-init logs privately. A healthy endpoint alone cannot identify the deployed commit.

### Verify storage from the learner terminal

After exiting SSH, repeat the identity checks and run the following in the same local shell. Keep the generated files in the private lab directory.

```bash
umask 077
run=$(mktemp -d "$LAB_DIR/check.XXXXXXXX")
url="http://$IP:8080"
[[ $(curl -fsS -o "$run/health.json" -w '%{http_code}' "$url/health") == 200 ]]
title="Synthetic $(basename "$run")"
code=$(curl -sS -o "$run/result.json" -w '%{http_code}' -H 'Accept: application/json' \
  --data-urlencode "title=$title" -d 'content=example&category=work' "$url/notes")
[[ $code == 201 ]]
KEY=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["key"])' "$run/result.json")
aws s3api get-object --bucket "$BUCKET" --expected-bucket-owner "$ACCOUNT" --key "$KEY" "$run/object.json"
python3 - "$run/object.json" "$title" <<'PYTHON'
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    if json.load(f) != dict(title=sys.argv[2], content="example", category="work"):
        sys.exit("Unexpected S3 payload")
PYTHON
```

Keep the key and original bytes together. Repeat with the category omitted to check for `general`. An invalid category must return 400. Retrieve any earlier key to a separate file and compare with `cmp` against its saved baseline.

## Final cleanup only after approval

1. Keep the instance and bucket until the lab owner approves teardown. Verify the session, account, region, instance, bucket ownership, original workspace and `terraform state list`. Preserve required evidence privately.
2. Stop writes and review every object before removing only approved lab data. The helper refuses to delete a nonempty bucket. If access is denied or unexpected data remains, stop and consult the instructor.
3. In the original `infra` directory, prepare `terraform plan -destroy -var-file="$LAB_DIR/lab.tfvars" -out="$LAB_DIR/cleanup.tfplan"`. Inspect the saved plan and verify all affected resources belong to this lab. Apply only that reviewed cleanup plan after explicit approval.
4. Verify the state and AWS resources after teardown. Keep state until cleanup is confirmed. Retire temporary credentials and dedicated local key material according to lab policy. Leave StudentCeiling and shared resources intact.
