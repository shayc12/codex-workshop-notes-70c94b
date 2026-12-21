#!/usr/bin/env bash
set -euo pipefail

url="http://127.0.0.1:8080/health"
if result=$(curl -fsS --max-time 5 --write-out $'\n%{http_code}' "$url"); then
  status="${result##*$'\n'}"
  body="${result%$'\n'*}"
  if [[ "$status" =~ ^2[0-9]{2}$ ]] && jq -e 'type == "object" and .status == "ok"' <<<"$body" >/dev/null 2>&1; then
    printf '%s\n' PASS
    exit 0
  fi
fi

printf '%s\n' FAIL
exit 1
