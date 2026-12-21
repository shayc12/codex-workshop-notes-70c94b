#!/usr/bin/env bash
url=http://127.0.0.1:8080/health
if result=$(curl -q -fs --noproxy '*' --max-time 5 -w '%{http_code}' "$url") &&
   [[ ${result: -3} == 200 ]] &&
   python3 -c 'import json, sys; sys.exit(json.load(sys.stdin)["status"] != "ok")' <<< "${result%???}" 2>/dev/null
then
    echo PASS
else
    echo FAIL
    exit 1
fi
