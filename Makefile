# Docker Compose Field Guide — local validation
# Run these before pushing. CI runs the same checks.
#
# Usage:
#   make lint          — run all checks
#   make lint-yaml     — YAML lint only
#   make lint-md       — Markdown lint only
#   make lint-shell    — ShellCheck only
#   make lint-lines    — giant-line regression check
#   make lint-mcp      — MCP server linter tests
#   make compose-check — validate Compose files
#   make boot-test FILE=<compose-file> — boot one stack and wait for healthy
#   make pin-audit     — scan every pinned image for fixable critical CVEs
#   make link-check    — check internal doc links

.PHONY: lint lint-yaml lint-md lint-shell lint-lines lint-mcp compose-check boot-test pin-audit link-check

lint: lint-yaml lint-md lint-shell lint-lines lint-mcp compose-check
	@echo ""
	@echo "All checks passed."

# ── YAML ──────────────────────────────────────────────────────────────
lint-yaml:
	@echo "=== YAML lint ==="
	@command -v yamllint >/dev/null 2>&1 \
		&& yamllint -d '{extends: default, rules: {line-length: {max: 300}, truthy: disable, document-start: disable}}' . \
		|| docker run --rm -v "$(CURDIR):/work:ro" -w /work pipelinecomponents/yamllint yamllint -d '{extends: default, rules: {line-length: {max: 300}, truthy: disable, document-start: disable}}' .

# ── Markdown ──────────────────────────────────────────────────────────
lint-md:
	@echo "=== Markdown lint ==="
	@command -v markdownlint-cli2 >/dev/null 2>&1 \
		&& markdownlint-cli2 '**/*.md' \
		|| docker run --rm -v "$(CURDIR):/work:ro" -w /work davidanson/markdownlint-cli2 '**/*.md'

# ── Shell ─────────────────────────────────────────────────────────────
lint-shell:
	@echo "=== ShellCheck ==="
	@command -v shellcheck >/dev/null 2>&1 \
		&& shellcheck scripts/*.sh \
		|| docker run --rm -v "$(CURDIR):/work:ro" koalaman/shellcheck scripts/*.sh

# ── Giant-line regression ─────────────────────────────────────────────
lint-lines:
	@echo "=== Giant-line check (max 300 chars) ==="
	@status=0; \
	for f in $$(find . -type f \( -name '*.md' -o -name '*.yml' -o -name '*.yaml' -o -name '*.sh' -o -name '*.json' -o -name '*.jsonc' -o -name '.env*' \) ! -path './.git/*'); do \
		result=$$(awk 'length > 300 {printf "  line %d: %d chars\n", NR, length}' "$$f"); \
		if [ -n "$$result" ]; then \
			echo "FAIL: $$f"; \
			echo "$$result"; \
			status=1; \
		fi; \
	done; \
	if [ "$$status" -eq 0 ]; then echo "PASS: No lines exceed 300 characters."; fi; \
	exit "$$status"

# ── Compose validation ────────────────────────────────────────────────
# boot-test.sh creates throwaway secrets, so no file is skipped and a real
# config error fails the target
COMPOSE_FILES := docker-compose.yml monitoring/docker-compose.yml quickstart/docker-compose.yml $(wildcard recipes/*/docker-compose.yml)

compose-check:
	@echo "=== Compose validation ==="
	@for f in $(COMPOSE_FILES); do scripts/boot-test.sh --config-only "$$f" || exit 1; done

# ── MCP server linter tests ───────────────────────────────────────────
lint-mcp:
	@echo "=== Linter tests ==="
	@cd mcp-server && python3 -m unittest

# ── Boot test (not part of `make lint` — pulls images, needs disk space) ─
# Usage: make boot-test FILE=recipes/traefik/docker-compose.yml
boot-test:
	@test -n "$(FILE)" || { echo "usage: make boot-test FILE=<compose-file>"; exit 2; }
	@scripts/boot-test.sh "$(FILE)"

# ── Pin audit (not part of `make lint` — pulls every image) ───────────
pin-audit:
	@scripts/pin-audit.sh

# ── Link check (local — offline, internal links only) ─────────────────
link-check:
	@echo "=== Internal link check ==="
	@command -v lychee >/dev/null 2>&1 \
		&& lychee --no-progress --offline '**/*.md' \
		|| docker run --rm -v "$(CURDIR):/work:ro" -w /work lycheeverse/lychee --no-progress --offline '**/*.md'
