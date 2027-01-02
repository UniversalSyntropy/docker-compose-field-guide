# Changelog

## [Unreleased]

### Fixed

- Hermes Agent recipe: the health check called `hermes gateway status`, which exits 0 even when
  the gateway is down. It now calls the gateway's health endpoint. Found by a probe in CI
- Dependabot: the placeholder image `your-app` is ignored (its lookup failed every run); the
  `/recipes` entry is removed because Dependabot does not find `recipes/<name>.yml` files —
  recipe pins currently get the CVE scan only
- Template, Nextcloud and Pi-hole did not start with their hardening on: Postgres, MariaDB,
  Redis, the Nextcloud app and Pi-hole start as root, chown their data and drop to a service
  user, which `cap_drop: ALL` blocks. Each service now adds back the minimal capabilities with
  an inline exception note (Best practices §3.2). Redis 8 also needs `SETPCAP`; Pi-hole FTL
  runs as root because `no-new-privileges` blocks its file capabilities
- Quickstart: Homepage health check used `localhost`, which did not reach the IPv4 listener
- Monitoring: the header now states that Prometheus and Grafana must own their data directories
- Quickstart: Homepage restarted in a loop — `PUID`/`PGID` made the entrypoint `chown` the app
  directory, which fails under `read_only` + `cap_drop: ALL`. Found by the first boot test
- MCP server: `mcp` dependency limited to `<2` — the 2.x SDK renamed `mcp.server.fastmcp`, so a
  fresh install failed on import and the CI smoke test failed

### Changed

- Roadmap: survey of seven Compose collections and app stores on GitHub, counting which apps
  each ships. A wave 4 of 12 stacks comes from it; the catalogue target is now 36
- `AGENTS.md` is now the one home of the agent rules. `CLAUDE.md` imports it, and the MCP tool
  `get_compose_standards` reads it. Added the verify commands and the exception rule
- **Recipes moved to one folder each:** `recipes/<name>.yml` is now
  `recipes/<name>/docker-compose.yml`, with secrets in `recipes/<name>/secrets/`. Run a recipe
  from its folder (`cd recipes/pihole && docker compose up -d`). The MCP tools `list_recipes`
  and `get_recipe` use recipe names (`pihole`); the old `pihole.yml` form still works.
  Dependabot now watches recipe pins
- Roadmap: recipe plan reviewed against upstream activity and GitHub stars. Target set at 24
  boot-tested recipes across eight categories, in three waves of 7. MinIO removed (archived);
  Caddy, Hermes Agent, Music Assistant, Authelia and Backrest added; a one-folder-per-recipe
  layout decided
- Pin refresh from the first pin audit: Traefik v3.6.2 → v3.8.3, Pi-hole 2026.05.0 → 2026.12.0,
  Nextcloud 32.0.5 → 32.0.15, MariaDB 11.8.4 → 11.8.10, Redis 7.4.9 → 7.4.12 (Nextcloud recipe).
  cAdvisor v0.55.1 → v0.62.0 and a new registry: upstream moved from `gcr.io/cadvisor/cadvisor`
  to `ghcr.io/google/cadvisor`, so the old pin could never show an update
- Template: Postgres 16.6 → 18.7. The data mount moved to `/var/lib/postgresql`, because the
  18+ image refuses the old `/var/lib/postgresql/data` mount (found by the CI boot test on the
  Dependabot bump). New gotcha in Best practices §4.1 and a Troubleshooting entry
- MCP server linter now parses the YAML and checks each service on its own (roadmap item 1.1).
  Findings name the service and are split into issues and advisories. A comment no longer
  satisfies a check; an untagged image behind a registry port is flagged; `privileged` and
  `# EXCEPTION:` comments are handled; three more standards are checked (`container_name`,
  `read_only`, secrets read from `.env`). Adds `pyyaml` as a dependency
- The `0.0.0.0` port finding is now an advisory with corrected text — a port with no host IP
  also publishes on every interface

### Added

- **Recipes (wave 1):** Caddy (reverse proxy with automatic HTTPS, compared with Traefik),
  Navidrome (music streaming) and Vaultwarden (password manager). Navidrome and Vaultwarden run
  non-root, read-only and with no capabilities — no security exception. All three are in the CI
  boot matrix
- **Recipes (wave 1):** n8n with PostgreSQL (secrets by `_FILE`, internal database network) and
  Home Assistant with Music Assistant (the guide's host-networking case)
- **Recipes (wave 1):** Hermes Agent, an AI agent gateway — with the limits an agent runtime
  needs (own data directory only, localhost-bound ports)
- **Recipes (wave 1):** gluetun with qBittorrent — the VPN sidecar pattern with a kill switch.
  CI starts a throwaway WireGuard server, so the tunnel is boot-tested for real
- **Recipes (wave 2):** Jellyfin (non-root, read-only, media mounted read-only) and AdGuard
  Home (the second DNS filter, compared with Pi-hole)
- **Recipes (wave 2):** Authelia single sign-on, with a config file and a disabled example user
  whose password hash nobody can use
- **Recipes (wave 2):** Paperless-ngx with Valkey and PostgreSQL, and Ollama with Open WebUI
  (model API on localhost only, telemetry off)
- **Recipes (wave 2):** Immich (server, machine learning, Valkey and its own PostgreSQL image)
  and the *arr suite (Prowlarr, Sonarr, Radarr, Seerr) with one shared data root
- **Recipes (wave 3):** Syncthing (web UI on localhost until a password is set), Beszel (hub,
  with the agent behind a Compose profile) and Stirling-PDF
- **Recipes (wave 3):** Forgejo (rootless image, no capabilities), wg-easy (`NET_ADMIN` and `NET_RAW` —
  kernel modules are loaded on the host), Mosquitto with Zigbee2MQTT, and Backrest (one
  read-only capability for backups)
- **Recipes (wave 4):** Memos, Audiobookshelf and Actual Budget (each non-root, read-only, no
  capabilities) and Excalidraw (stateless, pinned by image digest)
- **Recipes (wave 4):** Portainer CE (admin password from a secret), cloudflared (no ports, no
  volumes, no capabilities), Plex Media Server and Duplicati (one read-only capability)
- **Recipes (wave 4):** FreshRSS, BookStack, Firefly III and Linkwarden. The boot test now writes
  a Laravel-form key for any secret named `*app_key*`
- `scripts/boot-test.sh` prints each container's healthcheck output when a boot fails, and
  generates 64-character throwaway secrets
- **Skills and a command line tool** — a second, lower-token route beside the MCP server.
  `mcp-server/fieldguide.py` reads the guide by section (`toc`, `section`, `search`), lists
  recipes and runs the linter. Three skills in `.claude/skills/` (`compose-field-guide`,
  `compose-new`, `compose-review`) tell an agent when and how to use it. One rule from the guide
  costs about 700 tokens this way, against 17,100 for the whole file
- MCP server: `list_sections`, `get_section` and `search_guide` tools (14 tools in total)
- `scripts/pin-audit.sh` and a weekly Pin Audit workflow: scans every pinned image in the repo
  with Trivy and fails on a critical CVE that a newer version fixes (roadmap item 1.4). Findings that
  no newer tag fixes go in `.github/pin-audit/<image>.yaml` with a reason and an expiry date.
  The audit also runs on any pull request that changes a compose file. Kernel header
  findings (`linux-libc-dev`) are ignored for every image: a container runs the host's kernel
- `scripts/boot-test.sh`: boots a compose file with throwaway secrets and data, waits for every
  service to be healthy, then removes everything. CI now boots the template, monitoring,
  quickstart and all recipes with their hardening intact (roadmap item 1.2) — the old live test
  removed `cap_drop`, `no-new-privileges` and `read_only` before the boot
- `make boot-test FILE=<compose-file>` and `make lint-mcp`; `make compose-check` no longer
  hides config errors behind a SKIP message
- `mcp-server/compose_lint.py` runs as a CLI without MCP (`python mcp-server/compose_lint.py <file>`)
- Linter tests (`mcp-server/test_compose_lint.py`), run in CI
- v1.2 roadmap (`docs/ROADMAP.md`): verification depth (per-service linter, CI boot tests,
  `validate_compose` tool, pin-currency checks), a hardened blocks catalogue, and a
  three-wave recipe expansion across ~26 popular self-hosted stacks — each built with the
  guide, boot-tested, and its learnings rolled back into the guide

## [1.1.0] - 2026-06-12

### Added

- **GitHub metadata:** repo description, topics, and publication guide (`GITHUB-METADATA.md`)
- **Vault gitignore rules** and cross-system MCP instructions in `CLAUDE.md`
- **MCP server:** Model Context Protocol server exposing 11 tools for AI coding agents — compose standards, best practices, troubleshooting, annotated template, guides, recipes, scripts, and a compose linter (`mcp-server/`). Works with Claude Code, VS Code, Cursor, and any MCP-compatible client
- **Quickstart stack:** Homepage dashboard + Uptime Kuma monitoring — a working two-service demo that follows all field guide patterns (`quickstart/`)
- **Recipes:** Hardened compose templates for Pi-hole, Nextcloud (+MariaDB +Redis), and Traefik v3 reverse proxy with automatic HTTPS (`recipes/`)
- **Reverse proxy guide:** Architecture overview, Traefik quick start, certificate methods (HTTP challenge, DNS challenge, local CA), multi-stack networking (`docs/REVERSE-PROXY.md`)
- **Advanced secrets management guide:** SOPS + age, Doppler, git-crypt walkthrough with comparison table (`docs/SECRETS-MANAGEMENT.md`)
- **Dependabot:** Weekly checks for Docker image and GitHub Actions updates (`.github/dependabot.yml`)
- **Mermaid architecture diagram** in README showing User → Proxy → Networks → Containers → Volumes/Secrets flow
- **Live stack test** CI job — starts the root compose stack, verifies containers are running, tears down
- Recipe validation in CI and Makefile `compose-check`
- Pi-hole and Nextcloud commented scrape targets in Prometheus config
- `DOMAIN` and `ACME_EMAIL` variables in `.env.example` for Traefik recipe
- CONTRIBUTING.md — contributor guide with local validation instructions
- SECURITY.md — security policy for a documentation repository
- CHANGELOG.md
- Issue templates (bug report, feature request)
- Pull request template
- CI smoke test: imports the MCP server and runs the linter over all repo compose files
- INDEX.md entries for the quickstart stack and MCP server

### Fixed

- MCP server linter: untagged images (implicit `:latest`) are now flagged
- MCP server linter: success message no longer overclaims — notes that checks are
  document-wide heuristics

### Changed

- README: stated the dual human/agent purpose, added a currency note (pins and links rot —
  check the changelog date), listed the quickstart stack and MCP server under what's included
- Accuracy + link fixes from the 2026-06 full review: env precedence, prune behaviour,
  CIS control numbers, Pi-hole v6 env vars, Traefik ping healthcheck, CVE/EOL image bumps
- MCP server linter fixes from the same review: password patterns anchored to one line
  (compliant `secrets:` blocks no longer flag as inline passwords), real script descriptions
  in `list_scripts`, hardened path validation in the `get_*` tools
- Applied house style: sentence case headings across all 17 markdown files
- Replaced `&` with `and` in headings and updated all cross-file anchor links
- README: added separate "What this is not" section, quick start verification step,
  removed tagline blockquote
- Fixed all markdownlint violations (MD028, MD031, MD032, MD036, MD040, MD022, MD058)
- Converted emphasis-as-heading patterns to `####` headings (backup tiers, LLM prompts)
- Added language identifiers to all unlabeled code blocks
- Added `## Terms` heading to GLOSSARY.md for proper heading hierarchy
- Disabled MD060 (table column style) in markdownlint config
- Fixed incorrect display name in CLAUDE.md key documentation table

### Previously changed

- Wrapped 15 lines exceeding 300 characters across 4 markdown files (no content changes)
- Tightened CI line-length check from 500 to 300 characters
- Tightened yamllint from `relaxed` preset to targeted config
  (enables structural checks, disables noisy `truthy` and `document-start` rules)
- Expanded CI line-length check to cover `.json`, `.jsonc`, and `.env` files
- Added before/after hardening example to README (nginx)
- Added Trust & Limits section to README
- Added value proposition hook to README
- Updated Contributing section in README to reference CONTRIBUTING.md
- Added `strong` to allowed HTML elements in markdownlint config
