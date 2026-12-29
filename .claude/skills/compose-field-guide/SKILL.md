---
name: compose-field-guide
description: >-
  Docker Compose standards, hardened recipes and a verify loop from the Docker Compose Field
  Guide. Use when writing, changing, reviewing or debugging a docker-compose.yml or compose.yaml,
  when hardening a container (cap_drop, read_only, no-new-privileges, secrets, healthchecks,
  resource limits), or when a container restarts, is unhealthy or fails after a security change.
---

# Docker Compose Field Guide

Scope: Docker Engine 24+, Compose v2 (`docker compose`), self-hosted homelab or small team, LAN-facing.

Run every command below from the root of the field guide repo. If you are working in another
project, use the path where this repo is cloned. If the `docker-compose-field-guide` MCP server is
registered, its tools `list_sections`, `get_section`, `search_guide`, `get_recipe` and
`check_compose_text` do the same jobs.

## Read one section, not the guide

The best practices guide is about 17,000 tokens. Do not load it whole. A section is about 150
to 500 tokens.

```bash
python mcp-server/fieldguide.py toc best-practices --depth 2   # chapters, about 240 tokens
python mcp-server/fieldguide.py section best-practices 3.2     # one section, by number or title
python mcp-server/fieldguide.py search shm_size                # which sections mention a term
python mcp-server/fieldguide.py docs                           # the other guides
```

## The standards

The rules live in one place: [AGENTS.md](../../../AGENTS.md) at the repo root. Read it before you
write compose YAML. It is short.

## The loop

1. **Plan** — list the services, what each must persist, which ports must leave the host
2. **Start from a known-good file** — the annotated template (`docker-compose.yml`) or the
   closest recipe (`python mcp-server/fieldguide.py recipes`, then `recipe <name>`). Do not start
   from an upstream sample: those rarely carry the hardening
3. **Lint** — `python mcp-server/fieldguide.py lint <file>`. Fix every issue. Read every advisory
4. **Boot** — `scripts/boot-test.sh <file>` starts the stack with throwaway secrets, waits for
   healthy, then removes it. It pulls images: check free disk space first
5. **Document exceptions** — when a default cannot hold, keep it for the other services and write
   an inline `# EXCEPTION:` comment with the reason and the compensation (section 3.9)

A stack is done when the linter reports no issues and the boot test passes. Config validation
alone proves nothing about hardening: a hardened service can parse and still never start.

## Faults that cost the most time

| Symptom | Section to read |
| --- | --- |
| `chown: operation not permitted` or a restart loop after `cap_drop: ALL` | best-practices 3.2 |
| Container healthy by hand but unhealthy in Compose | troubleshooting "Step 6" |
| Postgres exits after a major version bump | troubleshooting "Postgres exits" |
| A security default cannot be applied | best-practices 3.9 |
| Data "disappeared" after a recreate | troubleshooting 1.4 |

## Safety

Warn and explain before `docker compose down -v`, any `prune`, and `--force-recreate`. The first
two delete data.
