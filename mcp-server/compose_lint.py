#!/usr/bin/env python3
"""Per-service linter for the Docker Compose Field Guide standards.

Pure module: depends on PyYAML only, no MCP import. Used by server.py
(check_compose_text) and runnable as a CLI:

    python compose_lint.py path/to/docker-compose.yml   # exit 1 on issues

Two finding levels:
  issue    — a standard the guide states without conditions
  advisory — a "where possible" standard, or a deviation that needs a
             documented exception (BEST-PRACTICES §3.9)
"""

import re
import sys

import yaml

SECRET_KEY = re.compile(r"PASSWORD|PASSWD|SECRET|TOKEN|API_?KEY", re.IGNORECASE)
# Log drivers that rotate via max-size; other drivers ship logs elsewhere
ROTATING_DRIVERS = {"json-file", "local"}


def lint_compose(text):
    """Return (issues, advisories, service_count) for compose YAML text.

    service_count is None when the text has no parseable services mapping;
    the caller then gets document-wide heuristics (snippet mode).
    """
    issues, advisories = [], []

    if re.search(r"^version:", text, re.MULTILINE):
        issues.append("Remove the 'version:' key — it is deprecated in Compose v2")

    services = _load_services(text)
    if services is None:
        issues.extend(_snippet_heuristics(text))
        return issues, advisories, None

    blocks = _service_blocks(text, services)
    for name, svc in services.items():
        if not isinstance(svc, dict):
            continue
        svc_issues, svc_adv = _lint_service(svc, "EXCEPTION" in blocks.get(name, ""))
        issues.extend(f"{name}: {m}" for m in svc_issues)
        advisories.extend(f"{name}: {m}" for m in svc_adv)
    return issues, advisories, len(services)


def format_report(issues, advisories, service_count):
    """Render findings; keeps the 'Issues found' / 'No issues found' prefixes."""
    if service_count is None:
        scope = (
            "Snippet mode: no parseable 'services:' mapping, so checks are "
            "document-wide heuristics. Pass a full compose file for "
            "per-service checks."
        )
    else:
        scope = f"Checked {service_count} service(s) individually."
    lines = []
    if issues:
        lines.append("Issues found:")
        lines.extend(f"- {i}" for i in issues)
    else:
        lines.append("No issues found by the rule checks.")
    if advisories:
        lines.append("")
        lines.append("Advisories (apply where possible, or document the exception):")
        lines.extend(f"- {a}" for a in advisories)
    lines.append("")
    lines.append(scope)
    return "\n".join(lines)


# --- per-service checks ---


def _lint_service(svc, has_exception_comment):
    issues, adv = [], []

    pin = _image_pin(svc.get("image"))
    if pin == "latest":
        issues.append("pin the image to an exact version tag — never :latest")
    elif pin == "untagged":
        issues.append("pin the image — an untagged image defaults to :latest")

    limits = _deploy_limits(svc)
    restart = svc.get("restart")
    if restart is None and not _dig(svc, "deploy", "restart_policy"):
        issues.append("set 'restart: unless-stopped'")
    elif str(restart) in ("no", "False"):
        issues.append("'restart: no' — set 'restart: unless-stopped'")
    elif restart is not None and restart != "unless-stopped":
        adv.append(f"restart is '{restart}' — the standard is 'unless-stopped'")

    if "mem_limit" not in svc and "memory" not in limits:
        issues.append("set mem_limit")
    if "cpus" not in svc and "cpus" not in limits:
        issues.append("set cpus")
    if "pids_limit" not in svc and "pids" not in limits:
        issues.append("set pids_limit")

    logging = svc.get("logging")
    if not isinstance(logging, dict):
        issues.append("configure log rotation (max-size: 10m, max-file: 3)")
    elif logging.get("driver", "json-file") in ROTATING_DRIVERS and "max-size" not in (
        logging.get("options") or {}
    ):
        issues.append("logging has no max-size — logs grow without limit")

    # Hardening. privileged overrides cap_drop, so report it once instead.
    # A documented exception (# EXCEPTION: in the service block) downgrades
    # a missing default to an advisory — the linter cannot read the reason.
    hardening = adv if has_exception_comment else issues
    note = " (EXCEPTION comment present — confirm it covers this)"
    note = note if has_exception_comment else ""
    if svc.get("privileged") is True:
        adv.append("privileged: true — needs a documented exception (§3.9)")
    elif "ALL" not in [str(c).upper() for c in _as_list(svc.get("cap_drop"))]:
        hardening.append("add 'cap_drop: [ALL]', then cap_add only what is needed" + note)
    sec_opts = [str(o).replace(" ", "") for o in _as_list(svc.get("security_opt"))]
    if not any(o in ("no-new-privileges:true", "no-new-privileges") for o in sec_opts):
        hardening.append("add 'security_opt: [no-new-privileges:true]'" + note)

    for key, kind in _secret_env(svc.get("environment")):
        if kind == "literal":
            issues.append(f"{key} holds an inline value — use a Docker secret (_FILE)")
        else:
            adv.append(f"{key} is read from .env or the shell — prefer a Docker secret")

    health = svc.get("healthcheck")
    if not isinstance(health, dict) or health.get("disable") is True:
        adv.append("no healthcheck — add one if the service has an HTTP or CLI endpoint")
    if svc.get("read_only") is not True:
        adv.append("root filesystem is writable — use read_only: true + tmpfs if the app allows")
    if "container_name" in svc:
        adv.append("container_name is set — avoid unless tooling needs a stable name")
    for port in _as_list(svc.get("ports")):
        host_ip = port.get("host_ip") if isinstance(port, dict) else str(port)
        if host_ip and str(host_ip).startswith("0.0.0.0"):
            adv.append(
                "port binds 0.0.0.0 (every interface, same as no host IP) — "
                "use 127.0.0.1 if only the host or a reverse proxy needs it"
            )
            break
    return issues, adv


def _image_pin(image):
    """Return 'latest', 'untagged' or None (pinned, variable, or no image)."""
    if not isinstance(image, str) or not image.strip():
        return None
    image = image.strip()
    if "@sha256:" in image:
        return None
    # The tag is after a colon in the last path segment; an earlier colon
    # is a registry port (localhost:5000/app)
    last = image.rsplit("/", 1)[-1]
    if "$" in last:
        return None
    if ":" not in last:
        return "untagged"
    return "latest" if last.rsplit(":", 1)[1] == "latest" else None


def _secret_env(environment):
    """Yield (key, 'literal' | 'interpolated') for secret-like env vars."""
    if isinstance(environment, list):
        pairs = [str(e).split("=", 1) if "=" in str(e) else [str(e), None] for e in environment]
    elif isinstance(environment, dict):
        pairs = list(environment.items())
    else:
        return
    for key, value in pairs:
        key = str(key)
        if not SECRET_KEY.search(key) or key.upper().endswith("_FILE"):
            continue
        if value is None or str(value).strip() == "":
            continue  # passed through from the shell at runtime
        value = str(value)
        if value.startswith("/run/secrets/"):
            continue
        yield key, ("interpolated" if "${" in value or value.startswith("$") else "literal")


def _deploy_limits(svc):
    limits = _dig(svc, "deploy", "resources", "limits")
    return limits if isinstance(limits, dict) else {}


def _dig(mapping, *keys):
    for key in keys:
        if not isinstance(mapping, dict):
            return None
        mapping = mapping.get(key)
    return mapping


def _as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


# --- parsing ---


def _load_services(text):
    try:
        doc = yaml.safe_load(text)
    except yaml.YAMLError:
        return None
    services = doc.get("services") if isinstance(doc, dict) else None
    return services if isinstance(services, dict) and services else None


def _service_blocks(text, services):
    """Map service name -> raw text of its block, comments included.

    safe_load drops comments, and exception notes live in comments.
    """
    try:
        root = yaml.compose(text)
    except yaml.YAMLError:
        return {}
    starts = []
    for key, value in root.value:
        if key.value == "services":
            starts = [(k.value, k.start_mark.line) for k, _ in value.value]
            end = value.end_mark.line + 1
    lines = text.split("\n")
    blocks = {}
    for i, (name, start) in enumerate(starts):
        stop = starts[i + 1][1] if i + 1 < len(starts) else end
        blocks[name] = "\n".join(lines[start:stop])
    return blocks


def _snippet_heuristics(text):
    """Document-wide text checks for fragments that are not a full file."""
    issues = []
    if re.search(r"image:\s*\S+:latest\b", text):
        issues.append("Pin images to exact version tags — never use :latest")
    for pattern in (
        r"PASSWORD=(?!.*_FILE)[^\$\{\n]\w+",
        r"password:[ \t]*['\"]?\w{3,}",
    ):
        if re.search(pattern, text, re.IGNORECASE):
            issues.append("Avoid inline passwords — use Docker secrets with the _FILE suffix")
            break
    return issues


def main(argv):
    if len(argv) != 2:
        print("usage: compose_lint.py <compose-file>", file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as handle:
        issues, advisories, count = lint_compose(handle.read())
    print(format_report(issues, advisories, count))
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
