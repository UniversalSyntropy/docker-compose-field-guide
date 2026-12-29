# Docker Compose Field Guide — agent instructions

This repo is a detailed Docker Compose reference. Follow these standards when working on Docker Compose tasks.

This file is the one home of the rules. `CLAUDE.md` imports it; the skills in `.claude/skills/`
and the MCP tool `get_compose_standards` read it.

## Scope

- **Target:** Docker Engine 24+ with Docker Compose v2 (`docker compose` plugin)
- **Environment:** self-hosted homelab or small team — LAN-facing, not internet-exposed

## Setup commands

```bash
# Validate compose file
docker compose config --quiet

# Deploy
docker compose up -d --wait

# Check status
docker compose ps

# Check logs
docker compose logs --tail=50 <service>
```

## Verify commands

```bash
# Lint: checks each service against the standards below; exit 1 on issues
python mcp-server/fieldguide.py lint <compose-file>

# Boot test: throwaway secrets and data, wait for healthy, clean up
scripts/boot-test.sh <compose-file>
```

A compose file is done when the linter reports no issues and the boot test passes. Config
validation alone does not prove a hardened service starts.

## Read the guide by section

The best practices guide is about 17,000 tokens. Read one section, not the file:

```bash
python mcp-server/fieldguide.py toc best-practices --depth 2
python mcp-server/fieldguide.py section best-practices 3.2
python mcp-server/fieldguide.py search <term>
```

## Compose standards

- Pin images to exact version tags — never `:latest`
- No `version:` key (deprecated in Compose v2)
- Avoid `container_name` unless tooling requires it
- Set `mem_limit`, `cpus`, `pids_limit` on every service
- Set `restart: unless-stopped` on every service
- Configure log rotation: `max-size: "10m"`, `max-file: "3"`
- Add healthchecks on all services with endpoints
- Use Docker secrets for passwords — never inline or in `.env`
- Apply security defaults: `cap_drop: [ALL]`, `no-new-privileges:true`
- Use `read_only: true` + `tmpfs` where possible
- Only publish ports that need external access
- Use named volumes or bind mounts for all persistent data
- When a default cannot hold for one service, keep it for the others and document the exception
  inline: `# EXCEPTION:` with the reason and the compensation (Best practices §3.9)

## Workflow

1. Plan first, YAML second
2. Validate before running: `docker compose config --quiet`
3. Patch minimally during debugging — don't rewrite working services
4. Test after every change: `docker compose ps`

## Safety — commands that need confirmation

These commands are destructive. Always warn and explain before running:

- `docker compose down -v` — deletes all project volumes (data loss)
- `docker system prune` — removes unused containers, networks, images
- `docker system prune -a --volumes` — removes everything not attached to running containers
- `docker volume prune` — removes volumes not attached to any container
- `--force-recreate` — restarts all containers even if config hasn't changed

Also: back up before a destructive operation, include rollback notes for a risky change, and
never force-push without confirmation.

## Troubleshooting loop

When something fails, follow this order:

1. **Validate** — `docker compose config`
2. **Inspect** — `docker compose ps`, check exit codes
3. **Logs** — `docker compose logs <service>`
4. **Minimal patch** — fix the specific issue
5. **Revalidate** — confirm fix, check nothing else broke

Full debugging playbook: [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)

## Scaling rules

- Only scale stateless services
- Remove `container_name` from anything that might scale
- Compose is manual `--scale`, not autoscaling

## MCP server

This repo includes an MCP server at `mcp-server/server.py`. If registered, call
`list_sections` and `get_section` to read one part of a guide, `search_guide` to find a term,
`get_compose_template`, `list_recipes` and `get_recipe` for known-good files, and
`check_compose_text` to lint compose YAML. Agents with a shell can use
`mcp-server/fieldguide.py` for the same jobs with no MCP setup.

See [mcp-server/README.md](mcp-server/README.md) for setup.

## File map

| What you need | Where to look |
|---------------|---------------|
| Compose best practices | [BEST-PRACTICES.md](docs/BEST-PRACTICES.md) |
| Troubleshooting & debugging | [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) |
| Docker basics | [DOCKER-BASICS.md](docs/DOCKER-BASICS.md) |
| Term definitions | [GLOSSARY.md](docs/GLOSSARY.md) |
| Topic finder | [INDEX.md](docs/INDEX.md) |
| Annotated template | [docker-compose.yml](docker-compose.yml) |
| Hardened recipes | [recipes/](recipes/) |
| Agent skills | [.claude/skills/](.claude/skills/) |
| Monitoring stack | [monitoring/](monitoring/) |
| Helper scripts | [scripts/](scripts/) |
| MCP server | [mcp-server/](mcp-server/README.md) |
