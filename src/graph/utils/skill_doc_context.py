from __future__ import annotations

import json
from typing import Any, Iterable

from langchain_core.messages import AIMessage, BaseMessage, ToolMessage


def _tool_message_text(message: ToolMessage) -> str:
    content = message.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                value = item.get("text") or item.get("content") or item.get("value")
                if isinstance(value, str) and value:
                    parts.append(value)
        return "\n".join(parts)
    if content is None:
        return ""
    return str(content)


def build_loaded_skill_docs_section(
    messages: list[BaseMessage],
    *,
    allowed_tool_names: Iterable[str],
    heading: str = "## Loaded Skill Docs",
) -> str:
    allowed = set(allowed_tool_names)
    if not allowed:
        return ""

    tool_call_meta: dict[str, dict[str, Any]] = {}
    for message in messages:
        if not isinstance(message, AIMessage) or not message.tool_calls:
            continue
        for call in message.tool_calls:
            if not isinstance(call, dict):
                continue
            tool_call_id = call.get("id")
            tool_name = call.get("name")
            if not tool_call_id or tool_name not in allowed:
                continue
            tool_call_meta[tool_call_id] = {
                "tool_name": tool_name,
                "doc": ((call.get("args") or {}) if isinstance(call.get("args"), dict) else {}).get("doc"),
            }

    sections: list[str] = []
    seen_docs: set[str] = set()

    for message in messages:
        if not isinstance(message, ToolMessage):
            continue
        meta = tool_call_meta.get(message.tool_call_id)
        if not meta:
            continue

        doc = meta.get("doc") or f"tool_call:{message.tool_call_id}"
        if doc in seen_docs:
            continue

        content = _tool_message_text(message).strip()
        if not content or content.startswith("Error:"):
            continue

        seen_docs.add(doc)
        sections.append(f"### {doc}\n{content}")

    if not sections:
        return ""

    return f"\n\n{heading}\n\n" + "\n\n---\n\n".join(sections)
