# Recipes

Hardened Docker Compose templates for popular homelab applications. Each recipe
follows the same security baseline as the root
[`docker-compose.yml`](../docker-compose.yml) — with exceptions documented
inline where an application requires them.

---

## Available Recipes

| Recipe | What it runs | Key exceptions |
| ------ | ------------ | -------------- |
| [pihole](pihole/docker-compose.yml) | Pi-hole DNS ad blocker | `NET_BIND_SERVICE`, `NET_RAW` (DNS + optional DHCP), entrypoint capabilities, FTL as root |
| [nextcloud](nextcloud/docker-compose.yml) | Nextcloud + MariaDB + Redis | `NET_BIND_SERVICE` (Apache), `SYS_NICE` (MariaDB), entrypoint capabilities, writable app dir |
| [traefik](traefik/docker-compose.yml) | Traefik v3 reverse proxy with HTTPS | `NET_BIND_SERVICE`, Docker socket (read-only) |
| [caddy](caddy/docker-compose.yml) | Caddy 2 reverse proxy with automatic HTTPS | `NET_BIND_SERVICE` |
| [navidrome](navidrome/docker-compose.yml) | Navidrome music streaming server | None — every default applies |
| [vaultwarden](vaultwarden/docker-compose.yml) | Vaultwarden password manager | None — every default applies |
| [n8n](n8n/docker-compose.yml) | n8n workflow automation + PostgreSQL | Entrypoint capabilities (PostgreSQL) |
| [home-assistant](home-assistant/docker-compose.yml) | Home Assistant + Music Assistant | Host networking (device discovery), writable root filesystem |
| [hermes-agent](hermes-agent/docker-compose.yml) | Hermes Agent AI gateway | Entrypoint capabilities + `KILL` (s6 init), writable root filesystem |
| [gluetun](gluetun/docker-compose.yml) | gluetun VPN client + qBittorrent routed through it | `NET_ADMIN` (tunnel and firewall), writable root filesystem |
| [jellyfin](jellyfin/docker-compose.yml) | Jellyfin media server | None — every default applies |
| [adguard-home](adguard-home/docker-compose.yml) | AdGuard Home DNS filtering | `NET_BIND_SERVICE` (ports 53 and 80) |
| [authelia](authelia/docker-compose.yml) | Authelia single sign-on | Writable root filesystem |
| [paperless-ngx](paperless-ngx/docker-compose.yml) | Paperless-ngx + Valkey + PostgreSQL | Entrypoint capabilities + `KILL` (s6 init), writable root filesystem |
| [ollama](ollama/docker-compose.yml) | Ollama model server + Open WebUI | Writable root filesystem (Open WebUI) |
| [immich](immich/docker-compose.yml) | Immich photo library + ML + Valkey + PostgreSQL | Entrypoint capabilities (database, Valkey), writable root filesystem |
| [arr](arr/docker-compose.yml) | Prowlarr, Sonarr, Radarr and Seerr | Entrypoint capabilities + `KILL` (s6 init), writable root filesystem |
| [syncthing](syncthing/docker-compose.yml) | Syncthing file sync | None — every default applies |
| [beszel](beszel/docker-compose.yml) | Beszel monitoring hub + agent | Agent only: host networking, Docker socket (read-only) |
| [stirling-pdf](stirling-pdf/docker-compose.yml) | Stirling-PDF toolbox | Entrypoint capabilities, writable root filesystem |
| [forgejo](forgejo/docker-compose.yml) | Forgejo Git hosting + PostgreSQL | Entrypoint capabilities (PostgreSQL only — Forgejo runs rootless) |
| [wg-easy](wg-easy/docker-compose.yml) | wg-easy WireGuard VPN server | `NET_ADMIN`, `NET_RAW`, writable root filesystem |
| [mosquitto](mosquitto/docker-compose.yml) | Mosquitto MQTT broker + Zigbee2MQTT | None. Zigbee2MQTT needs a radio, so CI boot-tests the broker only |
| [backrest](backrest/docker-compose.yml) | Backrest backup scheduler (restic) | `DAC_READ_SEARCH` (read any file to back it up) |
| [memos](memos/docker-compose.yml) | Memos notes | None — every default applies |
| [audiobookshelf](audiobookshelf/docker-compose.yml) | Audiobookshelf audiobooks and podcasts | None — every default applies |
| [actual](actual/docker-compose.yml) | Actual Budget personal finance | None — every default applies |
| [excalidraw](excalidraw/docker-compose.yml) | Excalidraw whiteboard (stateless, pinned by digest) | Entrypoint capabilities + `NET_BIND_SERVICE` (nginx) |
| [portainer](portainer/docker-compose.yml) | Portainer CE container manager | Docker socket (root on the host); no healthcheck (image has no shell) |
| [cloudflared](cloudflared/docker-compose.yml) | Cloudflare Tunnel connector (no ports, no volumes) | None — every default applies |
| [plex](plex/docker-compose.yml) | Plex Media Server | Entrypoint capabilities (s6); writable root filesystem |
| [duplicati](duplicati/docker-compose.yml) | Duplicati backups | Root with `DAC_READ_SEARCH` only; writable root filesystem |
| [freshrss](freshrss/docker-compose.yml) | FreshRSS feed reader (SQLite) | Entrypoint capabilities + `NET_BIND_SERVICE` (Apache); writable root filesystem |
| [bookstack](bookstack/docker-compose.yml) | BookStack wiki + MariaDB | Entrypoint capabilities (s6, nginx, MariaDB); writable root filesystem |
| [firefly-iii](firefly-iii/docker-compose.yml) | Firefly III personal finance + PostgreSQL | Entrypoint capabilities (Postgres); writable root filesystem |
| [linkwarden](linkwarden/docker-compose.yml) | Linkwarden bookmarks + PostgreSQL | Root with no capabilities; secrets read by a command wrapper |

---

## How to Use a Recipe

```bash
# 1. Go to the recipe folder — each recipe is one folder
cd recipes/<recipe>

# 2. Create required secrets (check the recipe header for specifics)
mkdir -p secrets

# 3. Validate the compose file
docker compose config --quiet

# 4. Deploy
docker compose up -d

# 5. Check status
docker compose ps
```

To test a recipe the way CI does — boot it with throwaway secrets and data, wait for healthy,
then remove everything — run `scripts/boot-test.sh recipes/<recipe>/docker-compose.yml` from the
repo root.

Each recipe is self-contained with its own secrets, networks, and volumes.
Read the header comments in each file for setup instructions.

---

## Security Baseline

Every recipe applies these defaults (or documents why it can't):

- `cap_drop: ALL` — drop all Linux capabilities, add back only what's needed
- `no-new-privileges:true` — block privilege escalation
- `read_only: true` where possible — immutable root filesystem
- Resource limits — `mem_limit`, `cpus`, `pids_limit` on every service
- Log rotation — `max-size: 10m`, `max-file: 3`
- Healthchecks — on every service with an available endpoint
- Network isolation — separate networks per trust zone
- Docker secrets — for all passwords (never inline or in `.env`)

"Entrypoint capabilities" means `CHOWN`, `SETGID`, `SETUID` and, where the image needs them,
`DAC_OVERRIDE` and `FOWNER`. Images that start as root, take ownership of their data and then
drop to a service user restart in a loop without them. Every recipe is boot-tested in CI with
its hardening on, so the listed set is the set that starts.

When a recipe breaks a default, the exception is documented with:

1. **Why** the exception is needed
2. **What compensates** for the relaxed control

See [BEST-PRACTICES.md §3.9](../docs/BEST-PRACTICES.md#39-documenting-security-exceptions)
for the exception documentation pattern.

---

[← Back to README](../README.md)
