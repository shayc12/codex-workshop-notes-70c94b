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

Open http://localhost:8080/ or the forwarded URL with a trailing slash. Enter a title and content, choose general, work or personal, and select **Save note**. Browser form submissions return to the editor and show the saved note in **My notes** when using local storage. API clients that request JSON receive HTTP 201 and a key. An omitted category defaults to general. An invalid category or blank title or content returns 400.

Run `./scripts/check_app.sh` from a second terminal. It expects HTTP 200 and JSON status `ok` from `/health`. The unit tests use temporary local storage and a mocked boto3 client (`jblabs-mock`) for S3 calls. They verify the request arguments and UTF-8 JSON payload, but do not contact AWS or prove a live bucket write.

**Compatibility.** The original Ubuntu 22.04 bootstrap failed because python-dateutil 4.0.0 requires Python 3.11 or newer. The existing server was recovered in place. The pinned dependencies and all 7 unit tests pass in an isolated Python 3.10.20 virtual environment on the training host; the interpreter was built from the SHA-256-verified official Python.org source archive. A fresh EC2 bootstrap with the corrected pins has not been tested.

## Prepare a first deployment

Skip this section for an existing deployment. Keep a private deployment directory outside Git for inputs, plans, SSH material and verification records. Keep the original Terraform working directory and its local state for the life of the lab. Never publish credentials, key files, state, plans, real variable files or saved notes. Commit the provider lock file.

Use Git, GitHub CLI, AWS CLI v2, Terraform >= 1.6 and < 2, Bash, curl and OpenSSH. Configure the learner CLI and Terraform to use the same current temporary lab session. Set `AWS_SHARED_CREDENTIALS_FILE` to the protected session file in your shell and clear conflicting profiles and credential variables. Keep credentials out of commands, logs and Git. Refresh expired sessions through the lab portal.

```bash
export AWS_DEFAULT_REGION=us-east-1 AWS_REGION=us-east-1
aws --version
terraform version
aws sts get-caller-identity --query Account --output text
gh api user --jq .login
git remote get-url origin
git rev-parse HEAD
git ls-remote origin refs/heads/main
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

Review the diff, run tests and push the approved source to the same public main. Compare local HEAD with public main using the commands above. Verify the saved instance ID, address and bucket owner. Connect using the dedicated SSH key and pinned host key. On the existing server, run the following commands.

```bash
cd /opt/notes-app
sudo -u notesapp git status -sb
sudo -u notesapp git rev-parse HEAD
read -r -p "Reviewed full main SHA? " sha
sudo bash scripts/update-app.sh "$sha"
sudo -u notesapp git rev-parse HEAD
systemctl is-active notes-app
./scripts/check_app.sh
```

The updater requires clean main, checks the remote SHA, pulls with `--ff-only`, verifies HEAD, installs requirements, restarts the service and checks health. Compare the final SHA with public main. App updates do not need Terraform or another bootstrap.

From the approved host, verify HTTP 200 on `/health`. Submit a unique synthetic form entry and capture its HTTP 201 key privately. With the learner CLI, run `aws s3api get-object --bucket "$BUCKET" --expected-bucket-owner "$ACCOUNT" --key "$KEY" "$OUT"` using the verified bucket, account, returned key and a new private output path. Compare the retrieved UTF-8 fields with the submission. Download historical keys to separate files and use `cmp` against their original baselines.

## Final cleanup only after approval

1. Keep the instance and bucket until the lab owner approves teardown. Verify the session, account, region, instance, bucket ownership, original workspace and `terraform state list`. Preserve required evidence privately.
2. Stop writes and review every object before removing only approved lab data. The helper refuses to delete a nonempty bucket. If access is denied or unexpected data remains, stop and consult the instructor.
3. In the original `infra` directory, prepare `terraform plan -destroy -var-file="$LAB_DIR/lab.tfvars" -out="$LAB_DIR/cleanup.tfplan"`. Inspect the saved plan and verify all affected resources belong to this lab. Apply only that reviewed cleanup plan after explicit approval.
4. Verify the state and AWS resources after teardown. Keep state until cleanup is confirmed. Retire temporary credentials and dedicated local key material according to lab policy. Leave StudentCeiling and shared resources intact.
