#!/usr/bin/env bash
set -euo pipefail
export AWS_DEFAULT_REGION=us-east-1 AWS_REGION=us-east-1 AWS_PAGER=""
[[ $bucket =~ ^jblabs-[a-z0-9-]{0,55}[a-z0-9]$ && $owner =~ ^[0-9]{12}$ ]] || exit 2
# The CLI and provider must use the same training account.
[[ $(aws sts get-caller-identity --query Account --output text) == "$owner" ]] || exit 1
head_bucket() {
    aws s3api head-bucket --bucket "$bucket" --expected-bucket-owner "$owner" >/dev/null
}
case "${1:-}" in
    check) head_bucket ;;
    create)
        if error=$(head_bucket 2>&1); then
            echo "Refusing to adopt an existing bucket" >&2
            exit 1
        fi
        [[ $error == *"(404)"* ]] || { echo "Cannot confirm bucket absence" >&2; exit 1; }
        aws s3api create-bucket --bucket "$bucket" >/dev/null
        head_bucket
        ;;
    delete)
        head_bucket
        # S3 atomically rejects DeleteBucket for nonempty buckets. Never empty it.
        aws s3api delete-bucket --bucket "$bucket" --expected-bucket-owner "$owner"
        ;;
    *) echo "Use create, check or delete" >&2; exit 2 ;;
esac
