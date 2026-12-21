#!/usr/bin/env bash
# Run with sudo on the deployed instance, passing the full public main SHA.
set -euo pipefail
[[ $EUID == 0 && $# == 1 && $1 =~ ^[0-9a-f]{40}$ ]] || {
    echo "Usage: sudo bash scripts/update-app.sh FULL_SHA" >&2
    exit 2
}
target=$1
checkout=$(systemctl show notes-app -p WorkingDirectory --value)
[[ $checkout == /opt/notes || $checkout == /opt/notes-app ]] || exit 1
cd "$checkout"
as_app() { runuser -u notesapp -- env GIT_TERMINAL_PROMPT=0 "$@"; }
update() {
    [[ $(as_app git branch --show-current) == main ]]
    status=$(as_app git status --porcelain --untracked-files=all)
    [[ -z $status ]] || { echo "Dirty checkout" >&2; exit 1; }
    remote=$(as_app git ls-remote --exit-code origin refs/heads/main)
    [[ ${remote%%[[:space:]]*} == "$target" ]] || { echo "Unexpected remote SHA" >&2; exit 1; }
    as_app git pull --ff-only origin main
    [[ $(as_app git rev-parse HEAD) == "$target" ]] || exit 1
    as_app .venv/bin/python -m pip install -r requirements.txt
    systemctl restart notes-app
    for attempt in {1..20}; do
        if systemctl is-active --quiet notes-app && as_app bash scripts/check_app.sh >/dev/null; then
            echo "PASS $target"
            return 0
        fi
        sleep 1
    done
    echo "FAIL health" >&2
    return 1
}
update
