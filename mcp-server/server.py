#!/usr/bin/env python3
"""MCP server for the Docker Compose Field Guide.

Exposes best practices, troubleshooting guides, hardened recipes, helper
scripts, and the annotated compose template as MCP tools. All file contents
are read dynamically from disk — the server never needs updating when
repository files change.
"""

import re
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from compose_lint import format_report, lint_compose

REPO_ROOT = Path(__file__).resolve().parent.parent

mcp = FastMCP("docker-compose-field-guide")


# --- Compose standards and best practices ---


@mcp.tool()
def get_compose_standards() -> str:
    """Load the Docker Compose coding standards from CLAUDE.md.

    Returns the compose rules that every docker-compose.yml must follow:
    image pinning, resource limits, security defaults, healthchecks,
    log rotation, network isolation, and the validation workflow.
    Call this before writing or reviewing any compose file.
    """
    path = REPO_ROOT / "CLAUDE.md"
    if path.exists():
        return path.read_text(encoding="utf-8")
    return f"[file not found: {path}]"


@mcp.tool()
def get_best_practices() -> str:
    """Load the full best practices guide (BEST-PRACTICES.md).

    Covers 21 sections: image pinning, resource limits, security hardening,
    healthchecks, secrets management, network isolation, logging, YAML
    anchors, dependency ordering, and more. Use this as the primary
    reference when building or auditing compose stacks.
    """
    path = REPO_ROOT / "docs" / "BEST-PRACTICES.md"
    if path.exists():
        return path.read_text(encoding="utf-8")
    return f"[file not found: {path}]"


@mcp.tool()
def get_troubleshooting() -> str:
    """Load the troubleshooting and debugging playbook.

    Step-by-step diagnostic workflow for common Docker Compose failures:
    container won't start, unhealthy status, networking issues, volume
    permission errors, OOM kills, and more.
    """
    path = REPO_ROOT / "docs" / "TROUBLESHOOTING.md"
    if path.exists():
        return path.read_text(encoding="utf-8")
    return f"[file not found: {path}]"


@mcp.tool()
def get_compose_template() -> str:
    """Load the annotated docker-compose.yml reference template.

    A fully commented compose file demonstrating every best practice:
    YAML anchors, security defaults, resource limits, healthchecks,
    secrets, network isolation, and dependency ordering. Copy and adapt
    this template when starting a new stack.
    """
    path = REPO_ROOT / "docker-compose.yml"
    if path.exists():
        return path.read_text(encoding="utf-8")
    return f"[file not found: {path}]"


# --- Guides ---


@mcp.tool()
def list_guides() -> str:
    """List all available documentation guides.

    Returns the filenames and first-line titles of all Markdown files in
    the docs/ directory. Use get_guide() to retrieve a specific one.
    """
    docs_dir = REPO_ROOT / "docs"
    if not docs_dir.is_dir():
        return "[docs/ directory not found]"
    lines = []
    for f in sorted(docs_dir.glob("*.md")):
        first_line = f.read_text(encoding="utf-8").split("\n", 1)[0]
        title = first_line.lstrip("# ").strip() if first_line.startswith("#") else f.name
        lines.append(f"{f.name}: {title}")
    if not lines:
        return "[no guide files found]"
    return "\n".join(lines)


@mcp.tool()
def get_guide(filename: str) -> str:
    """Load a specific documentation guide by filename.

    Args:
        filename: The guide filename (e.g. 'REVERSE-PROXY.md', 'GLOSSARY.md').
                  Use list_guides() to see available files.
    """
    docs_dir = REPO_ROOT / "docs"
    path = (docs_dir / filename).resolve()
    # Containment check first — same message as a missing file, so callers
    # can't probe for the existence of paths outside the repo
    if path == docs_dir or not path.is_relative_to(docs_dir):
        return f"[guide not found: {filename}]"
    if not path.is_file():
        return f"[guide not found: {filename}]"
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return f"[could not read {filename}: {exc.__class__.__name__}]"


# --- Recipes ---


@mcp.tool()
def list_recipes() -> str:
    """List available hardened Docker Compose recipes.

    Returns the name of every recipe: each is a folder in recipes/ that
    holds a docker-compose.yml. Each recipe is a hardened, boot-tested
    compose stack for a popular homelab application. Use get_recipe()
    to retrieve one.
    """
    recipes_dir = REPO_ROOT / "recipes"
    if not recipes_dir.is_dir():
        return "[recipes/ directory not found]"
    names = sorted(f.parent.name for f in recipes_dir.glob("*/docker-compose.yml"))
    if not names:
        return "[no recipes found]"
    return "\n".join(names)


@mcp.tool()
def get_recipe(filename: str) -> str:
    """Load a specific hardened Docker Compose recipe.

    Args:
        filename: The recipe name (e.g. 'pihole', 'nextcloud'). The old
                  form with a .yml suffix ('pihole.yml') still works.
                  Use list_recipes() to see available recipes.
    """
    recipes_dir = REPO_ROOT / "recipes"
    name = filename[:-4] if filename.endswith(".yml") else filename
    path = (recipes_dir / name / "docker-compose.yml").resolve()
    # The recipe folder must sit directly in recipes/ — same message as a
    # missing recipe, so callers can't probe paths outside the repo
    if not name or path.parent.parent != recipes_dir:
        return f"[recipe not found: {filename}]"
    if not path.is_file():
        return f"[recipe not found: {filename}]"
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return f"[could not read {filename}: {exc.__class__.__name__}]"


# --- Scripts ---


@mcp.tool()
def list_scripts() -> str:
    """List available Docker helper scripts.

    Returns the filenames and first-line descriptions of shell scripts
    in the scripts/ directory. These cover disk reporting, cleanup,
    and safe reset operations. Use get_script() to retrieve one.
    """
    scripts_dir = REPO_ROOT / "scripts"
    if not scripts_dir.is_dir():
        return "[scripts/ directory not found]"
    lines = []
    for f in sorted(scripts_dir.glob("*.sh")):
        # Try to extract the description from the script header
        content = f.read_text(encoding="utf-8")
        desc = f.name
        for line in content.split("\n"):
            line = line.strip()
            # Skip decoration banners (# ====) — take the first comment
            # line that contains actual words
            if line.startswith("# ") and re.search(r"[A-Za-z]", line):
                desc = line.lstrip("# ").strip()
                break
        lines.append(f"{f.name}: {desc}")
    if not lines:
        return "[no script files found]"
    return "\n".join(lines)


@mcp.tool()
def get_script(filename: str) -> str:
    """Load a specific Docker helper script.

    Args:
        filename: The script filename (e.g. 'safe-reset.sh', 'prune-unused.sh').
                  Use list_scripts() to see available files.
    """
    scripts_dir = REPO_ROOT / "scripts"
    path = (scripts_dir / filename).resolve()
    if path == scripts_dir or not path.is_relative_to(scripts_dir):
        return f"[script not found: {filename}]"
    if not path.is_file():
        return f"[script not found: {filename}]"
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return f"[could not read {filename}: {exc.__class__.__name__}]"


# --- Compose validation ---


@mcp.tool()
def check_compose_text(text: str) -> str:
    """Check docker-compose.yml text against field guide standards.

    Args:
        text: The compose YAML text to check. Pass the full file for
              per-service checks; a fragment gets document-wide heuristics.

    Returns issues (unconditional standards) and advisories ("where
    possible" standards and deviations that need a documented exception),
    each prefixed with the service name. Does not write to disk or run
    Docker commands.
    """
    return format_report(*lint_compose(text))


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
