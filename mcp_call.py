#!/usr/bin/env python
"""Call graph MCP tools from the command line (spawns stdio server as a child process).

Examples (PowerShell):
  uv run python mcp_call.py graphChat --message "给wms设计数据流程"
  uv run python mcp_call.py list_graph_tool_catalog
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from typing import Any


async def _call(tool_name: str, arguments: dict[str, Any]) -> Any:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(command="python", args=["-m", "src.graph.mcp"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)
            return result


def _extract_text(result: Any) -> str:
    """Best-effort extract textual content from MCP CallToolResult."""
    # MCP CallToolResult typically has `.content` which is a list of content items.
    content = getattr(result, "content", None)
    if isinstance(content, list) and content:
        parts: list[str] = []
        for item in content:
            text = getattr(item, "text", None)
            if isinstance(text, str):
                parts.append(text)
        if parts:
            return "\n".join(parts)
    # Fallback: try dict-like / repr
    try:
        return json.dumps(result, ensure_ascii=False, default=str)
    except Exception:
        return str(result)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="mcp_call.py")
    parser.add_argument("tool", help="MCP tool name, e.g. graphChat, list_graph_tool_catalog")
    parser.add_argument("--message", help="Message for graphChat")
    parser.add_argument("--thread-id", default="graph-cli", help="thread_id for graphChat")
    parser.add_argument("--context", default=None, help="JSON string context for graphChat")
    parser.add_argument(
        "--args",
        default=None,
        help="JSON string arguments for any tool (non-graphChat). Example: '{\"doc\":\"nodes/overview.md\"}'",
    )
    args = parser.parse_args(argv)

    tool = args.tool
    arguments: dict[str, Any] = {}

    if tool == "graphChat":
        if not args.message:
            print("error: graphChat requires --message", file=sys.stderr)
            return 2
        arguments["message"] = args.message
        arguments["thread_id"] = args.thread_id
        if args.context:
            try:
                arguments["context"] = json.loads(args.context)
            except json.JSONDecodeError:
                print("error: --context must be valid JSON", file=sys.stderr)
                return 2

    else:
        if args.args:
            try:
                arguments = json.loads(args.args)
            except json.JSONDecodeError:
                print("error: --args must be valid JSON", file=sys.stderr)
                return 2

    try:
        result = asyncio.run(_call(tool, arguments))
    except KeyboardInterrupt:
        return 130
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    text = _extract_text(result)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
