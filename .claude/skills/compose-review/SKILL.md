---
name: compose-review
description: >-
  Audit an existing docker-compose.yml against the Docker Compose Field Guide standards and
  report findings per service. Use when asked to review, audit, check or harden a compose file.
  Reports only; changes nothing unless asked.
argument-hint: <path to compose file>
---

# Review a compose file

Goal: a short, per-service report on `$ARGUMENTS`. Do not edit the file unless the user asks.

Read the `compose-field-guide` skill first if it is not loaded.

## Steps

1. **Lint** — `python mcp-server/fieldguide.py lint <file>`. The linter checks each service on
   its own and separates issues from advisories
2. **Read what the linter cannot see** — it does not judge: whether a published port needs to be
   published, whether a `cap_add` is the smallest set, whether an `# EXCEPTION:` comment gives a
   real reason, whether a healthcheck tests the right thing, network separation, backup of the
   data volumes
3. **Look up the rule for each finding** — `python mcp-server/fieldguide.py search <term>`, then
   `section`. Cite the section; do not restate the guide from memory
4. **Check the pins** — an exact tag is not a current tag. Say when you did not check currency

## Report format

Lead with one line: how many services, how many issues, how many advisories.

| Service | Finding | Level | Fix | Guide section |
| --- | --- | --- | --- | --- |

Then:

- **Not checked** — what you did not verify (image currency, a live boot, CVEs)
- **Suggested order** — the three changes with the most effect, first

Keep issues and advisories apart. An advisory with a documented exception is not a fault.
