#!/usr/bin/env python3
"""Section-level access to the field guide's Markdown files.

Pure module, standard library only. Used by fieldguide.py (CLI) and
server.py (MCP tools), so both read the guide the same way.

Why: BEST-PRACTICES.md is about 17,000 tokens. An agent that needs one
rule should read one section, not the file. toc() lists headings with an
approximate token size; section() returns one heading's text.
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs"
RECIPES_DIR = REPO_ROOT / "recipes"

_HEADING = re.compile(r"^(#{1,4})\s+(.+?)\s*#*\s*$")
_FENCE = re.compile(r"^\s*(```|~~~)")


class GuideError(Exception):
    """A request that cannot be answered; the message is safe to show."""


def approx_tokens(text):
    """Rough size estimate (characters / 4) — for budgeting, not billing."""
    return max(1, len(text) // 4)


# --- documents ---


def doc_names():
    """Names of the guides, without the .md suffix, in lower case."""
    return sorted(p.stem.lower() for p in DOCS_DIR.glob("*.md"))


def _doc_path(doc):
    wanted = doc.strip().lower()
    wanted = wanted[:-3] if wanted.endswith(".md") else wanted
    for path in DOCS_DIR.glob("*.md"):
        if path.stem.lower() == wanted:
            return path
    raise GuideError(f"guide not found: {doc}. Available: {', '.join(doc_names())}")


def _sections(path):
    """Yield (level, title, start_line, end_line) for every heading.

    A section runs to the next heading of the same or a higher level, so a
    chapter includes its subsections. '#' lines inside code fences are not
    headings.
    """
    lines = path.read_text(encoding="utf-8").split("\n")
    heads = []
    in_fence = False
    for number, line in enumerate(lines):
        if _FENCE.match(line):
            in_fence = not in_fence
            continue
        match = None if in_fence else _HEADING.match(line)
        if match:
            heads.append((len(match.group(1)), match.group(2).strip(), number))
    result = []
    for index, (level, title, start) in enumerate(heads):
        end = len(lines)
        for next_level, _, next_start in heads[index + 1:]:
            if next_level <= level:
                end = next_start
                break
        result.append((level, title, start, end))
    return lines, result


# --- table of contents, one section, search ---


def toc(doc, depth=3):
    """Headings of one guide down to `depth`, each with an approximate size."""
    path = _doc_path(doc)
    lines, sections = _sections(path)
    out = [f"{path.name} — about {approx_tokens(chr(10).join(lines))} tokens in full"]
    for level, title, start, end in sections:
        if level == 1 or level > depth:
            continue
        size = approx_tokens("\n".join(lines[start:end]))
        out.append(f"{'  ' * (level - 2)}{title}  (~{size} tokens)")
    return "\n".join(out)


def section(doc, heading):
    """Text of one section. `heading` is a number ('3.2') or part of a title."""
    path = _doc_path(doc)
    lines, sections = _sections(path)
    wanted = heading.strip().lower().lstrip("#§ ").strip()
    if not wanted:
        raise GuideError("give a section number (3.2) or part of a heading")

    def numbered(title):
        low = title.lower()
        return low.startswith(wanted + " ") or low.startswith(wanted + ". ")

    matches = [s for s in sections if s[1].lower() == wanted]
    if not matches and re.fullmatch(r"[\d.]+", wanted):
        matches = [s for s in sections if numbered(s[1])]
    if not matches:
        matches = [s for s in sections if wanted in s[1].lower() and s[0] > 1]
    if not matches:
        raise GuideError(f"no heading matches '{heading}' in {path.name}. Run toc to see the headings.")
    if len(matches) > 1:
        titles = "\n".join(f"- {s[1]}" for s in matches[:20])
        raise GuideError(f"'{heading}' matches {len(matches)} headings in {path.name}:\n{titles}")
    _, _, start, end = matches[0]
    return "\n".join(lines[start:end]).rstrip() + "\n"


def search(term, limit=10):
    """Sections that mention `term`, most hits first, across every guide."""
    needle = term.strip().lower()
    if len(needle) < 2:
        raise GuideError("give a search term of 2 or more characters")
    hits = []
    for path in sorted(DOCS_DIR.glob("*.md")):
        lines, sections = _sections(path)
        for index, (level, title, start, _) in enumerate(sections):
            # Count only the text directly under this heading, so a hit is
            # reported once, at the deepest heading that holds it
            own_end = sections[index + 1][2] if index + 1 < len(sections) else len(lines)
            body = lines[start:own_end]
            matching = [ln.strip() for ln in body if needle in ln.lower()]
            if matching and level > 1:
                hits.append((len(matching), path.stem.lower(), title, matching[0][:110]))
    if not hits:
        return f"no section mentions '{term}'"
    hits.sort(key=lambda h: (-h[0], h[1], h[2]))
    out = [f"{len(hits)} section(s) mention '{term}'" + (f"; top {limit}:" if len(hits) > limit else ":")]
    out += [f"- {doc} § {title}  ({count} hit{'s' if count > 1 else ''}) — {line}"
            for count, doc, title, line in hits[:limit]]
    return "\n".join(out)


# --- recipes ---


def recipe_names():
    """Each recipe is a folder in recipes/ that holds a docker-compose.yml."""
    return sorted(p.parent.name for p in RECIPES_DIR.glob("*/docker-compose.yml"))


def read_recipe(name):
    """Compose file of one recipe. The old 'pihole.yml' form still works."""
    short = name[:-4] if name.endswith(".yml") else name
    path = (RECIPES_DIR / short / "docker-compose.yml").resolve()
    # The folder must sit directly in recipes/ — same message as a missing
    # recipe, so callers can't probe paths outside the repo
    if not short or path.parent.parent != RECIPES_DIR.resolve() or not path.is_file():
        raise GuideError(f"recipe not found: {name}. Available: {', '.join(recipe_names())}")
    return path.read_text(encoding="utf-8")
