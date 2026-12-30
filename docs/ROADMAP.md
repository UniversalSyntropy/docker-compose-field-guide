# Roadmap — v1.2

v1.1.0 made the guide accurate. v1.2 makes it **verifiable**: deep enough validation that an
LLM (or a person) can generate a stack from the guide and have wrong output detected
mechanically, and a much larger recipe catalogue — built with the guide, then boot-tested.

Definition of done for everything below: it runs in CI, not just on one machine.

## Workstream 1 — verification depth

| # | Item | State | Why |
|---|---|---|---|
| 1 | Per-service linter: parse the YAML and check each service against the standards | Done (`mcp-server/compose_lint.py`) | One compliant service satisfied a check for the whole file |
| 2 | Live recipe boots in CI: `up -d --wait` with generated throwaway secrets, assert healthy | Done (`scripts/boot-test.sh`) | Config-only validation shipped broken recipes; the first boot run found 5 of 6 stacks did not start |
| 3 | `validate_compose` MCP tool: `docker compose config` + per-service lint in one call | Open | Exposes the verify loop to agents at generation time |
| 4 | Scheduled pin-currency check: known CVEs in pinned images | Done (`scripts/pin-audit.sh`) — EOL and tag currency for recipes still open | Pins rot — the first scan found fixable critical CVEs in 8 of 14 images |

## Workstream 2 — blocks catalogue

Recipes are whole files to imitate; imitation is where LLM drift happens. This workstream
extracts hardened, composable fragments with known-good anchors that get assembled instead:

- **Service blocks** — postgres, mariadb, valkey/redis, generic web app, browser/worker
  (with `shm_size`), each with its capability exceptions documented inline
- **Pattern blocks** — VPN sidecar pair (§7.6), reverse-proxy attachment, healthcheck +
  `depends_on` chain, log rotation and security anchors (`x-logging`, `x-security`)
- **Assembly rules** — which blocks combine, which networks they join, what each block
  needs from `.env`

Every block carries the same definition of done as a recipe: boots healthy in CI.

## Workstream 3 — recipe expansion

The aim: take the most commonly deployed self-hosted stacks, build each one *with* the guide,
boot-test it, document every exception inline, and merge it into `recipes/` plus the CI boot
matrix. Each wave deliberately exercises different guide patterns, so expanding the catalogue
also tests the guide itself.

The candidate list was reviewed on 2026-12-29 against upstream activity and GitHub stars; see
[Catalogue target](#catalogue-target-36-recipes) for the rules and the result.

### The loop for each stack

1. Assemble from the template and blocks (not from upstream's sample compose)
2. `docker compose config --quiet`, then lint
3. `up -d --wait` with test secrets — every service must reach healthy
4. Document each security exception inline (§3.9) — a recipe is not done while an
   undocumented exception exists
5. **Roll the learnings back into the guide** — every gotcha, broken assumption, or failed
   hardening from the test run becomes a Best Practices addition or TROUBLESHOOTING entry
   before the recipe merges. The §3.2 privilege-dropping gotcha and §7.6 VPN-sidecar section
   both came from exactly this loop; the test runs are how the guide earns its claims
6. Add to `recipes/` and the CI boot matrix; pin and verify every image tag

A recipe that boots first try still produces output for step 5 — at minimum, confirmation of
which guide defaults the upstream image tolerates. A recipe that fights back produces more.

### Catalogue target: 36 recipes

The target is 36 boot-tested recipes: the first 24 below — 3 that existed plus 21 in three waves
of 7 — and a fourth wave of 12 added after the [collection survey](#collection-survey-2026-12-30).
The number is a balance. It is enough to cover what a typical homelab runs, one or two stacks
per use, and small enough that every pin stays scanned and every stack stays boot-tested.

Selection rules:

- **Spread before depth** — each category below gets at least two recipes before any gets a fourth
- **Maintained upstream** — not archived, commits in the last 6 months (the guide's own T5 rule)
- **In demand** — GitHub stars are the proxy used here. They measure interest, not installs
- **A distinct pattern** — each recipe must exercise something the catalogue does not show yet

Star counts were read from the GitHub API on 2026-12-29. Verify demand and image pins again at
build time, per the README currency note.

| Category | Have | Wave 1 | Wave 2 | Wave 3 |
|---|---|---|---|---|
| Reverse proxy and access | Traefik | Caddy | Authelia | wg-easy |
| DNS and VPN | Pi-hole | gluetun + qBittorrent | AdGuard Home | |
| Secrets and identity | | Vaultwarden | | |
| Media | | Navidrome | Jellyfin, Immich, *arr suite | |
| Home automation | | Home Assistant + Music Assistant | | Mosquitto + Zigbee2MQTT |
| Automation and AI | | n8n, Hermes Agent | Ollama + Open WebUI | |
| Files and documents | Nextcloud | | Paperless-ngx | Stirling-PDF, Syncthing, Forgejo |
| Operations and backup | (quickstart, monitoring) | | | Beszel, Backrest |

### Wave 1 — requested stacks, distinct patterns

| Stack | Stars | Compose shape | Guide patterns exercised |
|---|---|---|---|
| Caddy | 80.6k | Single service + Caddyfile | Second reverse proxy — compare with Traefik honestly; automatic HTTPS, config mount `:ro` |
| gluetun + qBittorrent | 16.6k / 43.3k | VPN container + routed client | §7.6 VPN sidecar (`network_mode: service:`), `NET_ADMIN`, privilege-dropping entrypoint (§3.2) |
| n8n | 216.0k | App + Postgres (+ task runner) | Postgres block, healthcheck chain, env-fed config, encryption key as a secret |
| Navidrome | 25.7k | Single service + music mount | `read_only` showcase, `:ro` media volume, non-root `user:` |
| Home Assistant + Music Assistant | 93.4k / 3.5k | 2 services, host networking | Host networking trade-off (discovery, mDNS), USB device passthrough |
| Vaultwarden | 73.5k | Single service | Secrets handling, reverse-proxy TLS requirement, backup notes |
| Hermes Agent | 277.5k | To be confirmed at build time | Agent runtime with tool access — sandboxing, secrets for API keys, egress limits |

### Wave 2 — popular, heavier or more specialised

| Stack | Stars | Compose shape | Guide patterns exercised |
|---|---|---|---|
| Jellyfin | 61.1k | Single service + media mounts | Device passthrough (transcode), `:ro` media volumes |
| Immich | 124.8k | App + ML + Postgres + Valkey | Multi-service resource limits, `deploy.resources` reservations |
| *arr suite (Prowlarr, Sonarr, Radarr, Seerr) | 7.8k to 18.2k each | 4 services on top of the gluetun recipe | Shared volumes, profiles, multi-file composition |
| Paperless-ngx | 50.1k | App + Valkey + Postgres + worker | Privilege-dropping entrypoint (§3.2), `depends_on` chains |
| AdGuard Home | 39.7k | Single service | Port 53 binding conflicts, host DNS gotchas |
| Ollama + Open WebUI | 191.9k / 162.5k | 2 services | GPU passthrough — needs its own guide section first |
| Authelia | 30.1k | App + Valkey | Single sign-on in front of the proxy, forward-auth labels |

### Wave 3 — catalogue fill-out

| Stack | Stars | Compose shape | Guide patterns exercised |
|---|---|---|---|
| wg-easy | 27.9k | Single service | `NET_ADMIN` and sysctls — targeted `cap_add` done right |
| Mosquitto + Zigbee2MQTT | 11.6k / 16.0k | 2 services | USB passthrough, `read_only` broker, config mounts |
| Stirling-PDF | 100.2k | Single service | Large image, tmpfs sizing |
| Syncthing | 92.3k | Single service | Port strategy (LAN discovery), UID/GID volume ownership |
| Forgejo | not on GitHub | App + Postgres | SSH port mapping, data-volume layout |
| Beszel | 28.5k | Hub + agent | Docker socket `:ro` caveat (§3.5), hub and agent pattern |
| Backrest | 8.3k | Single service | Backup of the other stacks' volumes — closes the guide's backup section with a working example |

### Changes from the June list

| Stack | Change | Reason |
|---|---|---|
| MinIO | Removed | The repository was archived in April 2026 — fails the T5 rule |
| Caddy, Hermes Agent, Music Assistant, Authelia, Backrest | Added | Demand, or a pattern the list did not cover |
| Valkey | Replaces Redis in new recipes | Open-source fork, drop-in for the cache role |
| Seerr | Replaces a separate request manager in the *arr suite | Jellyseerr and Overseerr merged into it |
| gluetun | Moved to wave 1, as its own recipe | The VPN sidecar is the base for the *arr suite. Its repository moved owner — check the image name at build time |
| Dozzle, Portainer, Nginx Proxy Manager, Loki, BookStack, FreshRSS, Linkding, Mealie, Audiobookshelf | Moved to the backlog | Valid and maintained, but each repeats a pattern a higher-demand stack already shows |

### Collection survey (2026-12-30)

A second check on demand: which apps do the Compose collections and app stores on GitHub ship?
Seven were read — Coolify templates, Umbrel, Runtipi and CasaOS app stores, and the Haxxnet,
DoTheEvo and ChristianLempa collections — and each app counted by how many include it.

| In how many of 7 | Apps |
|---|---|
| 7 | Nextcloud, Portainer, Uptime Kuma |
| 6 | Gitea, Grafana, Home Assistant, Immich, Jellyfin, Pi-hole, Syncthing, Vaultwarden |
| 5 | AdGuard Home, Audiobookshelf, BookStack, Duplicati, Excalidraw, Firefly III, Linkwarden, Memos, n8n, Open WebUI, Plex, qBittorrent, Prowlarr, Radarr, Sonarr, Lidarr, Transmission |
| 4 | Actual Budget, Changedetection, cloudflared, code-server, Forgejo, FreshRSS, Ghost, Homepage, IT-Tools, Karakeep, Mealie, Navidrome, Paperless-ngx, PhotoPrism, Seerr, Wiki.js |

Most of the 24 sit in the top rows, which supports the plan. The survey also names popular
stacks the 24 do not cover.

### Wave 4 — from the survey

Twelve more, each in at least four of the seven collections. With wave 4 the target is 36
recipes (decided 2026-12-30).

| Stack | In N of 7 | Compose shape | Guide patterns exercised |
|---|---|---|---|
| Portainer CE | 7 | Single service | Docker socket access — full §3.5 treatment, socket proxy |
| Audiobookshelf | 5 | Single service + media mounts | Non-root user, `:ro` media |
| BookStack | 5 | App + MariaDB | `APP_KEY` secret, MariaDB block reuse |
| Plex | 5 | Single service | Host networking or published port trade-off, hardware transcode |
| Firefly III | 5 | App + Postgres + cron | Scheduled job container, `APP_KEY` secret |
| Linkwarden | 5 | App + Postgres | Next.js app with secrets by env, healthcheck chain |
| Memos | 5 | Single service | Smallest-recipe example: non-root, read-only |
| Excalidraw | 5 | Single service | Stateless service, strict read-only |
| Duplicati | 5 | Single service | Backup tool with read access to other stacks' data |
| cloudflared | 4 | Single service | Outbound-only tunnel — no published port at all |
| Actual Budget | 4 | Single service | Non-root, data volume ownership |
| FreshRSS | 4 | App + Postgres | Cron inside the container, Apache capabilities |

### Backlog (not counted in the 36)

Maintained and popular; build one when a wave is done or a contributor offers it: Nginx Proxy
Manager, Pangolin, Headscale, Authentik, Pocket ID, Frigate, Dify, Karakeep, Actual Budget,
BookStack, FreshRSS, Mealie, Linkding, Audiobookshelf, Dozzle, Portainer, Dockge, Grafana Loki,
Diun, SeaweedFS.

### Layout change: one folder per recipe

Done 2026-12-29. Recipes were single files (`recipes/<name>.yml`). Three things pushed
towards `recipes/<name>/docker-compose.yml`:

- Dependabot only finds compose files with a standard name, so recipe pins get no update PRs
- Several wave 1 stacks need config files beside the compose file (Caddyfile, Mosquitto config)
- A per-recipe README and `.env.example` keep each compose file short

The three existing recipes moved in one change, with the MCP server's recipe listing, before
wave 1 started.

## Sequencing

Workstream 1 items 1, 2 and 4 are done, so every recipe added from here inherits the linter,
the boot test and the CVE scan. Next: the one-folder-per-recipe layout change, then wave 1
recipes and the blocks catalogue grow together (each recipe built from blocks hardens the
blocks). The MCP `validate_compose` tool lands once wave 1 is in.

## Success criteria for v1.2

- Every recipe and block boots to healthy in CI — zero config-only validation
- The linter reports per service, not per document
- An agent can generate, validate, and fix a stack using only this repo's MCP tools
- The catalogue covers at least the wave 1 stacks (10 recipes); 36 is the target for the full plan

[← Back to README](../README.md)
