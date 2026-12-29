# Quick review — 2026-12-28

One reviewer pass over the repo at `3c8f6c6` (last commit on `main`: 2026-06-12).
Scope: MCP server, CI, pins, open GitHub items, and the two open task lists
(the [2026-06 review backlog](2026-06-11-full-review.md#backlog) and the [v1.2 roadmap](../ROADMAP.md)).

Not checked: technical accuracy of the guide text against the current Compose Spec,
external links, and a live boot of any stack.

## Verdict

The guide text and the server design still hold. The upkeep around them stopped in June.
One fault breaks a fresh install of the MCP server today, and eight dependency pull requests wait.
No v1.2 roadmap item has started.

## Findings

### Broken now

| # | Finding | Evidence | Fix size |
|---|---|---|---|
| F1 | A fresh install of the MCP server fails on import | `mcp-server/requirements.txt` holds `mcp>=1.2.0` with no upper limit. `mcp` 2.3.0 on Python 3.10 raises `ModuleNotFoundError: mcp.server.fastmcp` (FastMCP became `MCPServer` in 2.x) | 1 line (`mcp>=1.2.0,<2`), or a port to the 2.x API |
| F2 | The CI job "MCP Server Smoke Test" fails on each recent pull request | Same cause as F1. PR 29 (June) passed. PR 44 (August) and PR 47 (September) failed | Closed by F1 |
| F3 | Eight Dependabot pull requests are open | PRs 29, 35, 36, 40, 43, 44, 45, 47. The oldest is from 2026-06-22 | See [Pull request triage](#pull-request-triage) |
| F4 | Dependabot stopped | The update jobs for `/` and `/recipes` failed on 2026-09-07. No run exists after that date. The cause was not read (logs expired) | Read the Dependabot log on GitHub, then re-enable |
| F5 | `quickstart/` has no Dependabot entry | `.github/dependabot.yml` lists `/`, `/monitoring`, `/recipes` only | 12 lines |

### Linter (`check_compose_text`)

Each row was run against the function on 2026-12-28.

| # | Input | Result | Expected |
|---|---|---|---|
| L1 | Two services; the second has an image and nothing else | No issues | One finding for each missing control on the second service |
| L2 | A comment that contains `cap_drop` | The `cap_drop` check passes | Comments do not count |
| L3 | `image: localhost:5000/app` (registry port, no tag) | No pin finding | Untagged image finding |
| L4 | `DB_PASSWORD: abc` | No finding | Inline password finding (the pattern needs 4 characters) |
| L5 | `ports: ["8080:80"]` | No finding | See L6 |
| L6 | `0.0.0.0:8080:80` | "use 127.0.0.1 or omit the host for LAN access" | The message is wrong: a port with no host publishes on all interfaces, the same as `0.0.0.0` |

L1 is roadmap workstream 1 item 1 and backlog item 2. A YAML parse closes L1, L2 and L3 together.
The three standards with no check are still open: `container_name`, `read_only` with `tmpfs`, and secrets kept out of `.env`.

### CI and Makefile

| # | Finding | Evidence |
|---|---|---|
| C1 | The live stack test removes the hardening before the boot | `validate.yml` deletes `default-security`, `cap_drop`, `no-new-privileges` and `read_only` with `sed`. The guide's own rule in section 3.10 is not tested |
| C2 | No recipe, monitoring or quickstart stack boots in CI | Config check only. Roadmap workstream 1 item 2 |
| C3 | `make compose-check` cannot fail on the root file or a recipe | Each command ends in a SKIP message, which also hides a real config error |
| C4 | The smoke test holds a fixed list of six compose files | A new recipe is not linted until the list is edited |
| C5 | `make lint` has no MCP server check | CI runs it; the Makefile does not |

### Documents

| # | Finding | Evidence |
|---|---|---|
| D1 | "21 sections" is written in 8 files | `BEST-PRACTICES.md` has 22 level-2 headings. Not checked: which of them are numbered sections |
| D2 | "11 tools" is written in 6 files | Correct today (11 `@mcp.tool` functions). The count is a copy in each file |
| D3 | The sentence-case heading pass is still open | Backlog item 1. A rough search finds about 24 headings in the five named files |
| D4 | `CHANGELOG.md` has an Unreleased block from June | Only the roadmap entry |

## Open tasks

| Source | Item | State |
|---|---|---|
| Backlog 1 | Sentence-case headings in 5 files, with anchor updates | Open |
| Backlog 2 | Per-service linter and 3 missing checks | Open (same as roadmap 1.1) |
| Roadmap 1.1 | Per-service linter | Not started |
| Roadmap 1.2 | Recipe boot tests in CI | Not started |
| Roadmap 1.3 | `validate_compose` MCP tool | Not started |
| Roadmap 1.4 | Scheduled pin-currency check | Not started |
| Roadmap 2 | Blocks catalogue | Not started |
| Roadmap 3 | 26 recipes in three waves | Not started |
| Issue 48 | External request: SiteWatcher recipe (opened 2026-11-30 by the tool's maintainer) | No reply |

## Pull request triage

| PR | Change | Type | Note |
|---|---|---|---|
| 29 | `actions/checkout` 6 → 7 | CI, major | CI passed in June |
| 36 | `actions/setup-python` 5 → 7 | CI, major | Recheck after F1 |
| 40 | `markdownlint-cli2-action` 22 → 24.1.0 | CI, major | New rules can add lint findings |
| 35 | `node-exporter` v1.10.2 → v1.12.1 | Image, minor | Low risk |
| 45 | `prometheus` v3.9.1 → v3.14.0 | Image, minor | Low risk |
| 44 | `redis` 8.6.1 → 8.10.1 (root template) | Image, minor | The Nextcloud recipe stays on 7.4.9 |
| 47 | `grafana` 12.3.3 → 13.2.1 | Image, major | Read the release notes first |
| 43 | `postgres` 16.6 → 18.6 (root template) | Image, two majors | Check the data directory path in the 18 image before the merge |

Each target version is four to six months old now. A Dependabot rebase gives the current target.

## Reviewer thoughts

- **Upkeep before growth.** Three recipes went six months with no pin update. Twenty-six more recipes multiply that load.
  Roadmap item 1.4 (pin currency) is last in the sequence. It belongs before wave 1.
- **Wave 1 is eight stacks.** A cap of three stacks first (one single service, one with a database, the VPN group) tests the loop at a lower cost.
- **The boot test is the main gap.** C1 and C2 mean no hardened service is proven to start. The June review found two recipes that never worked. The same class of fault can return with each image bump.
- **The linter needs a parse, not more patterns.** PyYAML is one more dependency. It closes L1 to L3 and makes the three missing checks short.
- **Counts in prose drift.** D1 and D2 are copies of a fact. Remove the numbers from prose, or add a CI check that compares them.
- **Issue 48 needs a reply.** The roadmap rule is "assemble from the template, not from upstream's sample compose". The stack is not in a wave. Accept with that rule, or decline.

## Proposed order

| Step | Work | Size |
|---|---|---|
| 1 | F1: limit `mcp` below 2 | 1 line |
| 2 | F3 to F5: rebase and merge the low-risk pull requests, add `quickstart/` to Dependabot | 6 merges, 12 lines |
| 3 | L1 to L6: per-service linter with tests | About 150 lines and a test file |
| 4 | C1 to C5: boot matrix for the three recipes, Makefile fixes | About 80 lines of workflow |
| 5 | Issue 48 reply; PRs 43 and 47 after the boot matrix exists | Small |
| 6 | Roadmap 1.4, then the first three recipes | Medium |

[← Back to README](../../README.md)
