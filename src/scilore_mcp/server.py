"""Entry point: `scilore-mcp --library ~/SciLore --agent claude`."""

from __future__ import annotations

import argparse
import os
import sys

from . import __version__, prompts, resources, tools  # noqa: F401  (registers tools/resources/prompts)
from .app import lib, mcp


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="scilore-mcp", description="SciLore MCP server")
    parser.add_argument("--library", "-L", help="Library folder (default: $SCILORE_LIBRARY or ~/SciLore)")
    parser.add_argument("--agent", default=None, help="Name written to the change journal, e.g. claude")
    parser.add_argument("--transport", default="stdio", choices=["stdio", "streamable-http"])
    parser.add_argument("--version", action="version", version=f"scilore-mcp {__version__}")
    args = parser.parse_args(argv)
    if args.library:
        os.environ["SCILORE_LIBRARY"] = args.library
    if args.agent:
        os.environ["SCILORE_AGENT"] = args.agent
    try:
        lib()  # fail fast, with a readable message, if the library does not exist
    except FileNotFoundError as e:
        print(f"scilore-mcp: {e}", file=sys.stderr)
        raise SystemExit(2) from None
    mcp.run(args.transport)


if __name__ == "__main__":
    main()
