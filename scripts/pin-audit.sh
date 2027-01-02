#!/usr/bin/env bash
# =============================================================================
# pin-audit.sh — Scan every pinned image in the repo for fixable CVEs
# =============================================================================
# A pinned tag is safe on the day it is pinned. It then rots: v1.1.0 fixed a
# CVSS 10.0 pin that had sat for months. This script lists every `image:` in
# the repo's compose files and scans each with Trivy.
#
# Usage:
#   scripts/pin-audit.sh                 # CRITICAL, fixable only
#   PIN_AUDIT_SEVERITY=HIGH,CRITICAL scripts/pin-audit.sh
#
# Accepted findings live in .github/pin-audit/<image>.yaml, each with a
# reason and an expiry date.
# .github/pin-audit/policy.rego holds the rules that apply to every image.
#
# Exit code 1 if any image has a finding at the chosen severity that a newer
# version fixes. Pulls every image — check free disk space first.
# =============================================================================
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
severity="${PIN_AUDIT_SEVERITY:-CRITICAL}"
trivy_image="aquasec/trivy:0.77.0"
cache_dir="${PIN_AUDIT_CACHE:-${repo_root}/.pin-audit-cache}"
accept_dir="${repo_root}/.github/pin-audit"
summary="${GITHUB_STEP_SUMMARY:-/dev/null}"
mkdir -p "$cache_dir"

cd "$repo_root"
# Every image in a compose file; the template's placeholder is not a real image
images="$(grep -hE '^[[:space:]]*image:' docker-compose.yml ./*/docker-compose.yml recipes/*/docker-compose.yml \
  | sed -E 's/^[[:space:]]*image:[[:space:]]*//; s/[[:space:]]*#.*$//; s/^["'"'"']//; s/["'"'"']$//' \
  | grep -v '^your-app:' | sort -u)"

{
  echo "## Pin audit (${severity}, fixable only)"
  echo ""
  echo "| Image | Result |"
  echo "| --- | --- |"
} >> "$summary"

failed=0
while IFS= read -r image; do
  [ -n "$image" ] || continue
  echo "=== ${image} ==="
  # Accept list, one file per image repository (tag and registry port
  # stripped, "/" becomes "_"): .github/pin-audit/<name>.yaml
  repo="${image%@*}"
  case "${repo##*/}" in *:*) repo="${repo%:*}" ;; esac
  accept_file="${accept_dir}/$(echo "$repo" | tr '/' '_').yaml"
  accept_args=()
  note="pass"
  if [ -f "$accept_file" ]; then
    accept_args=(-v "${accept_file}:/accept.yaml:ro")
    note="pass (accept list applied)"
    echo "accept list: ${accept_file#"$repo_root"/}"
  fi
  scan() {
    docker run --rm \
      -v /var/run/docker.sock:/var/run/docker.sock:ro \
      -v "${cache_dir}:/root/.cache" \
      "${accept_args[@]+"${accept_args[@]}"}" \
      -v "${accept_dir}/policy.rego:/policy.rego:ro" \
      "$trivy_image" image --quiet --scanners vuln --ignore-unfixed \
      --ignore-policy /policy.rego \
      ${accept_args[@]+--ignorefile /accept.yaml} \
      --severity "$severity" --exit-code 1 --no-progress "$image"
  }
  # One retry: a scan can fail on a network or registry error, which is
  # not a finding
  if scan || { echo "retrying ${image} once"; sleep 5; scan; }; then
    echo "| \`${image}\` | ${note} |" >> "$summary"
  else
    echo "| \`${image}\` | **findings** |" >> "$summary"
    failed=$((failed + 1))
  fi
  # Keep disk use flat: the scan is done, drop the image and Trivy's copy
  # of its layers (the vulnerability database stays cached). Without this
  # a run over many images fills the disk and later scans fail.
  docker image rm "$image" >/dev/null 2>&1 || true
  docker run --rm -v "${cache_dir}:/c" alpine:3.21 rm -rf /c/trivy/fanal >/dev/null 2>&1 || true
done <<< "$images"

if [ "$failed" -gt 0 ]; then
  echo "FAIL: ${failed} image(s) have ${severity} findings with a fix available" >&2
  exit 1
fi
echo "PASS: no ${severity} findings with a fix available"
