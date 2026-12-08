import asyncio
import json

import httpx
import pytest
from mcp.client import Client
from scilore import demo

from scilore_mcp import app
from scilore_mcp.server import mcp


@pytest.fixture
def library(tmp_path, monkeypatch):
    """Offline demo library (same content as `scilore demo`, without network)."""

    def offline(*a, **k):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(demo, "add_paper", offline)
    lib, _ = demo.create_demo_library(tmp_path / "lib", fetch_pdf=False)
    monkeypatch.setenv("SCILORE_AGENT", "agent:test")
    monkeypatch.setattr(app, "_lib", lib.as_actor("agent:test"))
    return lib


class MCPClient:
    """Synchronous facade over the in-memory MCP client, so tests go through the real protocol."""

    def _run(self, coro_fn):
        async def go():
            async with Client(mcp) as c:
                return await coro_fn(c)

        return asyncio.run(go())

    def call(self, name, **args):
        res = self._run(lambda c: c.call_tool(name, args))
        assert not res.is_error, res.content
        sc = res.structured_content
        if isinstance(sc, dict) and set(sc) == {"result"}:  # lists / scalars are wrapped by the SDK
            return sc["result"]
        if sc is not None:
            return sc
        text = res.content[0].text if res.content else ""
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return text

    def tools(self):
        return self._run(lambda c: c.list_tools()).tools

    def read(self, uri):
        return self._run(lambda c: c.read_resource(uri)).contents[0].text

    def prompt(self, name, **args):
        return self._run(lambda c: c.get_prompt(name, args)).messages[0].content.text

    def prompts(self):
        return [p.name for p in self._run(lambda c: c.list_prompts()).prompts]


@pytest.fixture
def client(library):
    return MCPClient()
