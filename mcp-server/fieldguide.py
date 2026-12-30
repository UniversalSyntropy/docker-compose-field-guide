#!/usr/bin/env python3
"""fieldguide — read the guide by section and lint compose files, no MCP.

    python mcp-server/fieldguide.py docs
    python mcp-server/fieldguide.py toc best-practices
    python mcp-server/fieldguide.py section best-practices 3.2
    python mcp-server/fieldguide.py search no-new-privileges
    python mcp-server/fieldguide.py recipes
    python mcp-server/fieldguide.py recipe pihole
    python mcp-server/fieldguide.py lint path/to/docker-compose.yml

An agent with a shell can use this in place of the MCP server: nothing is
loaded into context until a command runs, and each command returns one
section, not a whole guide. `lint` needs PyYAML; the rest is standard
library only.
"""

import argparse
import sys

import guide_index


def main(argv=None):
    parser = argparse.ArgumentParser(prog="fieldguide", description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("docs", help="list the guides")
    p = sub.add_parser("toc", help="headings of one guide, with approximate token sizes")
    p.add_argument("doc")
    p.add_argument("--depth", type=int, default=3, choices=(2, 3, 4))
    p = sub.add_parser("section", help="one section, by number (3.2) or heading text")
    p.add_argument("doc")
    p.add_argument("heading", nargs="+")
    p = sub.add_parser("search", help="sections that mention a term, across every guide")
    p.add_argument("term", nargs="+")
    sub.add_parser("recipes", help="list the recipes")
    p = sub.add_parser("recipe", help="print one recipe's compose file")
    p.add_argument("name")
    p = sub.add_parser("lint", help="check a compose file; exit 1 on issues")
    p.add_argument("file")
    args = parser.parse_args(argv)

    try:
        if args.command == "docs":
            print("\n".join(guide_index.doc_names()))
        elif args.command == "toc":
            print(guide_index.toc(args.doc, args.depth))
        elif args.command == "section":
            print(guide_index.section(args.doc, " ".join(args.heading)), end="")
        elif args.command == "search":
            print(guide_index.search(" ".join(args.term)))
        elif args.command == "recipes":
            print("\n".join(guide_index.recipe_names()))
        elif args.command == "recipe":
            print(guide_index.read_recipe(args.name), end="")
        elif args.command == "lint":
            import compose_lint  # needs PyYAML; the other commands do not

            return compose_lint.main(["compose_lint.py", args.file])
    except guide_index.GuideError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
