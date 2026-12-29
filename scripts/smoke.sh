#!/usr/bin/env bash
# Writes a note through the Service, then expects it (and any extra titles) from every running pod.
# Usage: smoke.sh <title-to-write> [title-that-must-already-exist ...]
set -euo pipefail

forward() { # <resource> <local-port> <remote-port>
  kubectl port-forward "$1" "$2:$3" >/dev/null &
  pid=$!
  curl --fail -s --retry 15 --retry-delay 1 --retry-all-errors "http://127.0.0.1:$2/ready" >/dev/null
}

forward service/fastapi-cloud-deploy 8080 80
curl --fail -s -X POST http://127.0.0.1:8080/notes -H 'content-type: application/json' -d "{\"title\":\"$1\"}"
echo
kill "$pid"

# Ready pods only, without the ones being replaced (those have a deletionTimestamp).
pods=$(kubectl get pods -l app=fastapi-cloud-deploy -o json | jq -r '.items[]
  | select(.metadata.deletionTimestamp == null and .status.containerStatuses[0].ready) | .metadata.name')
port=8081
count=0
for pod in $pods; do
  forward "pod/$pod" "$port" 8000
  notes=$(curl --fail -s "http://127.0.0.1:$port/notes")
  kill "$pid"
  for title in "$@"; do
    grep -q "\"$title\"" <<<"$notes" || { echo "$pod does not see '$title'"; exit 1; }
  done
  echo "$pod sees: $*"
  port=$((port + 1))
  count=$((count + 1))
done
test "$count" -ge 2 || { echo "expected at least 2 ready pods, got $count"; exit 1; }
