#!/usr/bin/env bash
# =============================================================================
# boot-test.sh — Start a compose file and assert every service gets healthy
# =============================================================================
# Config validation proves the YAML parses. It does not prove a hardened
# service starts. This script boots the stack with throwaway secrets and a
# throwaway data directory, waits for healthy, then removes everything.
#
# Usage:
#   scripts/boot-test.sh <compose-file>                 # boot and wait
#   scripts/boot-test.sh --config-only <compose-file>   # validate only
#
# Environment:
#   BOOT_TEST_TIMEOUT    seconds to wait for healthy (default 240)
#   BOOT_TEST_OVERRIDE   extra compose file merged on top (e.g. CI port remap)
#
# It pulls every image in the file. Check free disk space first — a stack
# with a database and an app can need several GB.
#
# Safe to re-run. Uses its own project name, so it never touches a running
# stack — but it does publish the file's ports, so stop a live copy first.
# =============================================================================
set -euo pipefail

config_only=0
if [ "${1:-}" = "--config-only" ]; then
  config_only=1
  shift
fi
if [ $# -ne 1 ] || [ ! -f "$1" ]; then
  echo "usage: $0 [--config-only] <compose-file>" >&2
  exit 2
fi

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
compose_file="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
compose_dir="$(dirname "$compose_file")"
name="$(basename "$compose_dir")-$(basename "$compose_file" .yml)"
name="$(echo "$name" | tr -c 'a-zA-Z0-9\n' '-' | tr '[:upper:]' '[:lower:]')"
project="boottest-${name}"
work_dir="${repo_root}/.boot-test/${name}"
timeout="${BOOT_TEST_TIMEOUT:-240}"

files=(-f "$compose_file")
if [ -n "${BOOT_TEST_OVERRIDE:-}" ]; then
  files+=(-f "$BOOT_TEST_OVERRIDE")
fi

# Throwaway data directory; every other variable falls back to .env.example
mkdir -p "$work_dir"
export DATA_DIR="${work_dir}/data"
export TZ="${TZ:-UTC}"
compose() {
  docker compose --project-directory "$compose_dir" -p "$project" "${files[@]}" "$@"
}

# Throwaway secrets: create each file secret that does not exist yet, and
# remember which ones we made so real secrets are never removed
created_secrets=()
while IFS= read -r rel; do
  secret_path="${compose_dir}/${rel}"
  if [ ! -e "$secret_path" ]; then
    mkdir -p "$(dirname "$secret_path")"
    case "$secret_path" in
      # Laravel apps (BookStack, Firefly III) need 32 random bytes as base64
      *app_key*) printf 'base64:%s' "$(head -c 32 /dev/urandom | base64 | tr -d '\n')" > "$secret_path" ;;
      # 64 hex characters: some apps reject a short key
      *) printf '%s' "$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')" > "$secret_path" ;;
    esac
    created_secrets+=("$secret_path")
  fi
done < <(sed -n 's/^[[:space:]]*file:[[:space:]]*\([^[:space:]#]*\).*/\1/p' "$compose_file")

cleanup() {
  status=$?
  if [ "$config_only" -eq 0 ]; then
    compose down -v --remove-orphans >/dev/null 2>&1 || true
    # Containers may leave root-owned files; remove them from a container
    docker run --rm -v "${work_dir}:/w" alpine:3.21 sh -c 'rm -rf /w/data' \
      >/dev/null 2>&1 || true
  fi
  for secret_path in "${created_secrets[@]+"${created_secrets[@]}"}"; do
    rm -f "$secret_path"
    rmdir "$(dirname "$secret_path")" 2>/dev/null || true   # only if now empty
  done
  rm -rf "$work_dir" 2>/dev/null || true
  rmdir "${repo_root}/.boot-test" 2>/dev/null || true
  exit "$status"
}
trap cleanup EXIT

echo "=== ${compose_file#"$repo_root"/}: config ==="
compose config --quiet
if [ "$config_only" -eq 1 ]; then
  echo "PASS: config is valid"
  exit 0
fi

# Bind-mount sources must exist first: Docker creates a missing source as a
# root-owned directory, which breaks single-file mounts (acme.json)
compose config --format json | python3 -c '
import json, os, sys
data_dir = os.environ["DATA_DIR"]
for svc in json.load(sys.stdin).get("services", {}).values():
    for vol in svc.get("volumes", []):
        src = vol.get("source", "")
        if vol.get("type") != "bind" or not src.startswith(data_dir):
            continue
        if os.path.splitext(src)[1]:
            os.makedirs(os.path.dirname(src), exist_ok=True)
            if not os.path.exists(src):
                open(src, "w").close()
                os.chmod(src, 0o600)
        else:
            # World-writable stands in for correct host ownership, whatever
            # UID the service runs as. Capability faults still show.
            os.makedirs(src, exist_ok=True)
            os.chmod(src, 0o777)
'

echo "=== boot: up -d --wait (timeout ${timeout}s) ==="
if ! compose up -d --wait --wait-timeout "$timeout"; then
  echo "FAIL: stack did not reach healthy" >&2
  compose ps -a >&2 || true
  compose logs --tail 40 >&2 || true
  # What the healthcheck itself printed — container logs do not show it
  for id in $(compose ps -a -q); do
    docker inspect --format '{{.Name}} health: {{if .State.Health}}{{range .State.Health.Log}}[exit {{.ExitCode}}] {{.Output}}{{end}}{{else}}none{{end}}' "$id" \
      2>/dev/null | tail -c 1500 >&2 || true
  done
  exit 1
fi

echo "=== state ==="
compose ps -a --format '{{.Service}}: {{.State}} {{.Health}}'
bad="$(compose ps -a --format '{{.Service}} {{.State}} {{.Health}}' \
  | awk '$2 != "running" || $3 == "unhealthy" || $3 == "starting"')"
if [ -n "$bad" ]; then
  echo "FAIL: not running and healthy:" >&2
  echo "$bad" >&2
  exit 1
fi
echo "PASS: every service is running and healthy"
