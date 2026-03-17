#!/usr/bin/env python
"""Smoke-test the graph MCP stdio server locally.

Run (recommended):
  uv run python mcp_smoke_test.py

This script spawns the server as a child process and calls a couple of tools.
"""

from __future__ import annotations

import asyncio
import json


async def main() -> int:
    try:
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
    except Exception as e:
        print(f"missing_mcp_client={e}")
        return 2

    params = StdioServerParameters(command="python", args=["-m", "src.graph.mcp"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            tool_names = [t.name for t in getattr(tools, "tools", [])]
            print(f"tools_count={len(tool_names)}")
            print("tools_sample=" + json.dumps(tool_names[:20], ensure_ascii=False))

            catalog = await session.call_tool("list_graph_tool_catalog", {})
            # call_tool returns a CallToolResult; extract text content best-effort.
            print("catalog_ok=" + ("true" if catalog is not None else "false"))

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

