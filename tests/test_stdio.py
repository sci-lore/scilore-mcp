"""Smoke test over the real stdio transport (the way Claude Desktop / Claude Code start the server)."""

import asyncio
import json
import sys

from mcp import StdioServerParameters
from mcp.client import Client
from scilore import Library


def test_stdio_roundtrip(tmp_path):
    root = tmp_path / "lib"
    Library.init(root, "stdio test").create("project", "Thesis", data={"status": "active"})
    params = StdioServerParameters(command=sys.executable, args=["-m", "scilore_mcp", "--library", str(root),
                                                                "--agent", "claude"])

    async def go():
        async with Client(params) as c:
            ov = await c.call_tool("library_overview", {})
            made = await c.call_tool("create_entity", {"type": "idea", "title": "From stdio", "link_to": "thesis"})
            return [json.loads(r.content[0].text) for r in (ov, made)]

    ov, made = asyncio.run(go())
    assert ov["you_are"] == "agent:claude" and ov["projects"][0]["key"] == "thesis"
    assert made["proposed"]
    assert Library.open(root).get("from-stdio")["created_by"] == "agent:claude"
