# MCP server

A [Model Context Protocol](https://modelcontextprotocol.io/) server that
exposes the Docker Compose Field Guide as tools for AI coding agents. Works
with Claude Code, VS Code, Cursor, and any MCP-compatible client.

## Requirements

- Python 3.10+
- `mcp>=1.2.0,<2` (`pip install -r mcp-server/requirements.txt`) — the `mcp.server.fastmcp`
  module used by `server.py` only exists from 1.2.0, and 2.x renamed it
- `pyyaml>=6.0` — the linter parses the compose file (installed by the same command)

## Available tools

| Tool | What it returns |
| --- | --- |
| `get_compose_standards` | Compose coding standards from AGENTS.md |
| `list_sections` | Headings of one guide, each with an approximate token size |
| `get_section` | One section of a guide, by number (`3.2`) or heading text |
| `search_guide` | Which sections mention a term, across every guide |
| `get_best_practices` | Full best practices guide (about 17,000 tokens — prefer `get_section`) |
| `get_troubleshooting` | Troubleshooting and debugging playbook |
| `get_compose_template` | Annotated docker-compose.yml reference template |
| `list_guides` | All documentation guides (filename + title) |
| `get_guide` | A specific guide by filename |
| `list_recipes` | Available hardened recipe names |
| `get_recipe` | A specific recipe by filename |
| `list_scripts` | Helper scripts with descriptions |
| `get_script` | A specific helper script |
| `check_compose_text` | Validate compose YAML against field guide standards |

### Read one section, not the guide

`get_best_practices` returns the whole guide: about 17,000 tokens for any question.
`list_sections` then `get_section` answers the same question for a few hundred:

| Call | Approximate tokens |
| --- | --- |
| `get_best_practices` | 17,100 |
| `list_sections("best-practices", depth=2)` | 240 |
| `get_section("best-practices", "3.2")` | 450 |
| A typical subsection (median of 86) | 140 |

Token figures are estimates (characters ÷ 4), measured on 2026-12-29.

### The same jobs without MCP

An agent with a shell needs no MCP server. `fieldguide.py` reads the guide by section and runs
the linter. Nothing loads into context until a command runs:

```bash
python mcp-server/fieldguide.py toc best-practices --depth 2
python mcp-server/fieldguide.py section best-practices 3.2
python mcp-server/fieldguide.py search no-new-privileges
python mcp-server/fieldguide.py recipes
python mcp-server/fieldguide.py recipe pihole
python mcp-server/fieldguide.py lint docker-compose.yml
```

The skills in [`.claude/skills/`](../.claude/skills/) tell an agent when and how to use these
commands. See [AGENT-SETUP.md §9](../docs/AGENT-SETUP.md#9-skills-and-the-fieldguide-command).

### The linter

The `check_compose_text` tool is a linter. Pass it a full compose file and it
checks each service on its own. Findings carry the service name and one of two levels:

| Level | Meaning | Checks |
| ----- | ------- | ------ |
| Issue | A standard with no conditions | Image pin, `restart`, `mem_limit`, `cpus`, `pids_limit`, log rotation, `cap_drop: ALL`, `no-new-privileges`, inline secrets, `version:` key |
| Advisory | A "where possible" standard, or a deviation that needs a documented exception | Healthcheck, `read_only`, `container_name`, `privileged`, secrets read from `.env`, `0.0.0.0` port binding |

A `# EXCEPTION:` comment inside a service block (see
[Best practices §3.9](../docs/BEST-PRACTICES.md#39-documenting-security-exceptions)) turns a missing
`cap_drop` or `no-new-privileges` on that service into an advisory. The linter cannot read the
reason, so check that the comment covers the control.

A fragment with no `services:` mapping gets document-wide text heuristics only.

The linter also runs without MCP, and exits with code 1 when it finds an issue:

```bash
python mcp-server/compose_lint.py docker-compose.yml
```

Run the tests with `cd mcp-server && python -m unittest`.

---

## Register with Claude Code

Register globally so every Claude Code session has access:

```bash
claude mcp add \
  --transport stdio \
  --scope user \
  docker-compose-field-guide -- \
  python3.10 <PATH_TO_REPO>/mcp-server/server.py
```

Replace `<PATH_TO_REPO>` with the absolute path to your clone of this repo.

> **Note:** Any Python ≥ 3.10 with the `mcp` package works — the snippets name `python3.10`
> explicitly because the system `python3` is often older.

After registration, the agent can call tools like `get_best_practices` or
`check_compose_text` in any project without extra configuration.

## Register with VS Code and GitHub Copilot

VS Code registers MCP servers in a dedicated `mcp.json` file with a top-level
`"servers"` key (the old `"mcp"` block in `settings.json` is deprecated). Run
"MCP: Open User Configuration" from the command palette, or edit the file
directly (macOS path: `~/Library/Application Support/Code/User/mcp.json`):

```json
{
  "servers": {
    "docker-compose-field-guide": {
      "command": "python3.10",
      "args": ["<PATH_TO_REPO>/mcp-server/server.py"],
      "type": "stdio"
    }
  }
}
```

Replace `<PATH_TO_REPO>` with the absolute path to your clone.

Copilot agents that support MCP tool use can then call field guide tools
directly during chat and inline editing sessions.

## Register with Cursor

Create a `.cursor/mcp.json` file in your home directory or project root:

```json
{
  "mcpServers": {
    "docker-compose-field-guide": {
      "command": "python3.10",
      "args": ["<PATH_TO_REPO>/mcp-server/server.py"]
    }
  }
}
```

Replace `<PATH_TO_REPO>` with the absolute path to your clone.

Cursor agents can then call `get_best_practices`, `check_compose_text`, and
all other tools during chat and composer sessions.

---

## Test the server

Use the MCP Inspector for interactive testing:

```bash
npx @modelcontextprotocol/inspector python3.10 mcp-server/server.py
```

Or use the MCP test suite, which lives in a private repo (`ai-tools`):

```bash
cd <PATH_TO_AI_TOOLS>/mcp-test-suite
python3.10 src/client.py python3.10 <PATH_TO_REPO>/mcp-server/server.py
```

Expected output: `Discovered 11 tool(s)` with all tools listed.

Run the dedicated validator to confirm required tools are present:

```bash
python3.10 src/validate_field_guide.py <PATH_TO_REPO>/mcp-server/server.py
```

Expected output: `Server status: HEALTHY` with all required tools passing.

---

## How it works

The server uses [FastMCP](https://github.com/modelcontextprotocol/python-sdk)
to expose repository files as MCP tools over Stdio transport. All file contents
are read dynamically from disk on every tool call — the server never needs
updating when repository files change.

## Using MCP with LLM prompts

If your coding agent has access to this MCP server, you can skip pasting
context into prompts. Instead of copying the best practices document into a
prompt, the agent calls `get_best_practices` or `check_compose_text` directly.

For example, instead of the manual prompts in
[Section 19 of the best practices](../docs/BEST-PRACTICES.md#19-llm-assisted-stack-design-workflow),
ask your agent:

> "Use the docker-compose-field-guide MCP to review this compose file
> against field guide standards."

The agent calls `check_compose_text` and `get_best_practices` to provide
the same review without manual context.

---

[← Back to README](../README.md)
