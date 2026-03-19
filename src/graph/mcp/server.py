from __future__ import annotations

from types import MappingProxyType
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.messages.tool import ToolMessage

from .registry import (
    GRAPH_SERVICE_REGISTRY,
    TOOL_REGISTRY,
    build_runtime_config,
    invoke_graph_service,
    invoke_graph_tool,
    list_graph_services,
    list_graph_tools,
)


def _get_args_fields(args_schema: Any) -> list[tuple[str, bool, Any]]:
    """Return (field_name, required, default) in definition order."""
    if args_schema is None:
        return []

    model_fields = getattr(args_schema, "model_fields", None)  # Pydantic v2
    if isinstance(model_fields, (MappingProxyType, dict)):
        fields: list[tuple[str, bool, Any]] = []
        for name, field in model_fields.items():
            try:
                required = bool(field.is_required())  # type: ignore[attr-defined]
            except Exception:
                default = getattr(field, "default", None)
                required = default is None and getattr(field, "default_factory", None) is None
            default = getattr(field, "default", None)
            fields.append((name, required, default))
        return fields

    v1_fields = getattr(args_schema, "__fields__", None)  # Pydantic v1
    if isinstance(v1_fields, dict):
        fields = []
        for name, field in v1_fields.items():
            required = bool(getattr(field, "required", False))
            default = getattr(field, "default", None)
            fields.append((name, required, default))
        return fields

    return []


def _build_tool_wrapper(tool_name: str, tool: Any):
    """Create an async wrapper with a signature matching the tool args schema."""
    args_schema = getattr(tool, "args_schema", None)
    fields = _get_args_fields(args_schema)

    params: list[str] = []
    args_dict_items: list[str] = []
    for name, required, default in fields:
        if not name.isidentifier():
            fields = []
            break
        if required:
            params.append(name)
        else:
            params.append(f"{name}={repr(default)}")
        args_dict_items.append(f"'{name}': {name}")

    if not fields:
        fn_src = f"""
async def {tool_name}(arguments=None, token=None, project_id=None, thread_id='graph-mcp', metadata=None):
    return await invoke_graph_tool(
        {tool_name!r},
        arguments or {{}},
        token=token,
        project_id=project_id,
        thread_id=thread_id,
        metadata=metadata,
    )
"""
    else:
        params_src = ", ".join(params)
        args_src = ", ".join(args_dict_items)
        fn_src = f"""
async def {tool_name}({params_src}, token=None, project_id=None, thread_id='graph-mcp', metadata=None):
    return await invoke_graph_tool(
        {tool_name!r},
        {{{args_src}}},
        token=token,
        project_id=project_id,
        thread_id=thread_id,
        metadata=metadata,
    )
"""

    namespace: dict[str, Any] = {"invoke_graph_tool": invoke_graph_tool}
    exec(fn_src, namespace)
    fn = namespace[tool_name]
    fn.__doc__ = getattr(tool, "description", "") or f"Graph tool: {tool_name}"
    return fn


def create_server() -> Any:
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "The optional 'mcp' package is required to run the graph MCP server. "
            "Install dependencies via uv/pip to enable it."
        ) from exc

    mcp = FastMCP("graph")

    @mcp.tool()
    async def list_graph_tool_catalog() -> list[dict[str, Any]]:
        """Return the graph tool catalog exposed by this project."""
        return list_graph_tools()

    @mcp.tool()
    async def graphChat(
        message: str,
        context: dict[str, Any] | None = None,
        thread_id: str = "graph-chat",
        token: str | None = None,
        project_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Run the embedded graph coordinator loop for a single user message.

        This is the recommended high-level entrypoint for app building:
        - data structure (collections/fields)
        - workflows (flows/nodes)
        - pages/routes/uiSchema
        """

        from ..chat_graph import graph as graph_runtime

        state: dict[str, Any] = {
            "messages": [HumanMessage(content=message)],
            "context": context or {},
        }
        resolved_project_id = project_id
        if resolved_project_id is None and isinstance(state["context"], dict):
            resolved_project_id = state["context"].get("project_id")

        run_config = build_runtime_config(
            token=token,
            project_id=resolved_project_id,
            thread_id=thread_id,
            metadata=metadata,
        )
        result = await graph_runtime.ainvoke(state, config=run_config, context={"thread_id": thread_id})

        messages = result.get("messages", []) if isinstance(result, dict) else []
        last_ai: AIMessage | None = None
        tool_calls: list[dict[str, Any]] = []
        tool_messages: list[dict[str, Any]] = []
        if isinstance(messages, list):
            for msg in reversed(messages):
                if isinstance(msg, AIMessage):
                    last_ai = msg
                    break
            for msg in messages:
                if isinstance(msg, AIMessage) and msg.tool_calls:
                    for call in msg.tool_calls:
                        if isinstance(call, dict):
                            tool_calls.append(call)
                if isinstance(msg, ToolMessage):
                    tool_messages.append(
                        {
                            "tool_call_id": msg.tool_call_id,
                            "content": msg.content,
                        }
                    )

        return {
            "thread_id": thread_id,
            "answer": (last_ai.content if last_ai else ""),
            "tool_calls": tool_calls,
            "tool_messages": tool_messages,
        }

    for tool_name, tool in TOOL_REGISTRY.items():
        wrapper = _build_tool_wrapper(tool_name, tool)
        try:
            decorator = mcp.tool()  # type: ignore[call-arg]
            decorator(wrapper)
        except TypeError:
            mcp.tool()(wrapper)  # type: ignore[misc]

    @mcp.tool()
    async def list_graph_service_catalog() -> list[dict[str, Any]]:
        """Return the graph service catalog exposed by this project."""
        return list_graph_services()

    @mcp.tool()
    async def invoke_graph_service_call(
        service_name: str,
        operation: str,
        arguments: dict[str, Any] | None = None,
        token: str | None = None,
    ) -> Any:
        """Invoke a graph service operation by name."""
        return await invoke_graph_service(service_name, operation, arguments or {}, token=token)

    @mcp.tool()
    async def list_graph_service_tool_names() -> list[str]:
        """Return a stable list of service tool name prefixes (informational)."""
        names: list[str] = []
        for definition in GRAPH_SERVICE_REGISTRY.values():
            for operation in definition.operations:
                names.append(f"graph_service__{definition.name}__{operation}")
        names.sort()
        return names

    return mcp


def main() -> None:
    create_server().run()


if __name__ == "__main__":
    main()
