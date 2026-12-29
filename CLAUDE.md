# Docker Compose Field Guide — project instructions

The rules for this repo — scope, compose standards, workflow, safety, verify commands and the
file map — live in one file, shared by every coding agent:

@AGENTS.md

## Skills

This repo ships three skills in `.claude/skills/`. Claude Code loads them when you work here:

| Skill | Use |
|-------|-----|
| `compose-field-guide` | Standards, section-level lookup of the guide, and the lint and boot loop |
| `compose-new` | Build a new hardened stack or recipe (`/compose-new <app>`) |
| `compose-review` | Audit a compose file and report per service (`/compose-review <file>`) |

To use them in other projects, copy the three folders to `~/.claude/skills/`.

## MCP server

The MCP server (`mcp-server/server.py`) exposes the guide as tools. See
[mcp-server/README.md](mcp-server/README.md) for setup. The skills and the
`mcp-server/fieldguide.py` command do the same jobs without it.

## Cross-system MCP integration

Before suggesting architectural changes to this repo, check the `obsidian-vault`
and `llm-house-style` MCP servers if they are available in the session:

- **`llm-house-style`** — load style rules, check drafts for banned phrases,
  and select the correct template before writing or editing documentation
- **`obsidian-vault`** — search the knowledge base for prior decisions,
  append checkpoint entries to the daily log after significant changes

If neither server is registered, proceed without them — but note the gap.
