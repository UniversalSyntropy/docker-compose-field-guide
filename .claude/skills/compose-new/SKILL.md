---
name: compose-new
description: >-
  Build a new hardened Docker Compose stack for one or more named apps, using the Docker Compose
  Field Guide template, recipes, linter and boot test. Use when asked to create, write or
  scaffold a compose file or a new recipe.
argument-hint: <app name> [more apps]
---

# Build a new compose stack

Goal: a compose file for `$ARGUMENTS` that follows the field guide standards, passes the linter
with no issues, and boots to healthy.

Read the `compose-field-guide` skill first if it is not loaded. It holds the commands and the loop.

## Steps

1. **Check for a recipe** — `python mcp-server/fieldguide.py recipes`. If one exists for the app,
   start from it and stop reinventing
2. **Facts before YAML** — for each image find: the exact current version tag, the user it runs
   as, the paths it writes to, the ports it listens on, and whether its entrypoint starts as root
   and then drops privileges. Read the image's own documentation; do not guess a tag
3. **Assemble** — copy the service shape from the template or the closest recipe. Keep the
   anchors (`x-logging`, `x-security`). One network per trust zone. Passwords as Docker secrets
4. **Lint** — `python mcp-server/fieldguide.py lint <file>`
5. **Boot** — `scripts/boot-test.sh <file>`. When a service restarts, read its log line first,
   then section 3.2. Add back the smallest set of capabilities that makes it start
6. **Write the exceptions down** — one `# EXCEPTION:` comment per relaxed default, with the
   reason and the compensation

## Done when

- The linter prints "No issues found"
- The boot test prints "PASS: every service is running and healthy"
- Every advisory is either fixed or covered by an `# EXCEPTION:` comment
- Every image has an exact version tag that you confirmed exists

For a recipe in this repo, also: put it in `recipes/<name>/docker-compose.yml` with a usage
header, add it to the boot matrix in `.github/workflows/validate.yml`, add a row to
`recipes/README.md`, and add a changelog entry.

Report what you built, the exceptions you took, and anything you could not verify.
