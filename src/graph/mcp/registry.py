from __future__ import annotations

import inspect
import json
from dataclasses import dataclass
from typing import Any, Callable

from ..services.collection_service import CollectionService
from ..services.field_service import FieldService
from ..services.flow_service import FlowService
from ..services.page_service import PageService
from ..services.project_service import ProjectService
from ..services.record_service import RecordService
from ..tools import all_tools


def _snake_to_camel(name: str) -> str:
    parts = name.split("_")
    if not parts:
        return name
    return parts[0] + "".join(part[:1].upper() + part[1:] for part in parts[1:] if part)


def _tool_schema(tool: Any) -> dict[str, Any]:
    args_schema = getattr(tool, "args_schema", None)
    if not args_schema:
        return {}
    if hasattr(args_schema, "model_json_schema"):
        return args_schema.model_json_schema()
    if hasattr(args_schema, "schema"):
        return args_schema.schema()
    return {}


def _json_or_raw(value: Any) -> Any:
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    return value


def build_runtime_config(
    *,
    token: str | None = None,
    project_id: str | None = None,
    thread_id: str = "graph-mcp",
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    merged_metadata = dict(metadata or {})
    if token:
        merged_metadata.setdefault("token", token)
    if project_id:
        merged_metadata.setdefault("project_id", project_id)
    return {
        "configurable": {"thread_id": thread_id},
        "metadata": merged_metadata,
    }


_TOOL_BY_SNAKE_NAME = {tool.name: tool for tool in all_tools}


def _build_aliases() -> dict[str, Any]:
    aliases: dict[str, str] = {
        # Common legacy aliases in prompt templates / user habits
        "fetchCollections": "list_collections",
        "fetchFields": "list_fields",
        "callDataStructureManager": "call_data_structure_manager",
        "callDataFlowManager": "call_data_flow_manager",
        "callDataPageManager": "call_data_page_manager",
        # Workflow tool legacy camelCase aliases
        "createFlow": "create_flow",
        "updateFlow": "update_flow",
        "getFlow": "get_flow",
        "createNode": "create_node",
        "updateNode": "update_node",
        "deleteNode": "delete_node",
        "executeFlow": "execute_flow",
        "getFlowExecutions": "get_flow_executions",
        "listFlows": "list_flows",
        "deleteFlow": "delete_flow",
        # Common CRUD camelCase aliases
        "listProjects": "list_projects",
        "getCurrentProject": "get_current_project",
        "setCurrentProject": "set_current_project",
        "createProject": "create_project",
        "updateProject": "update_project",
        "deleteProject": "delete_project",
        "listCollections": "list_collections",
        "createCollection": "create_collection",
        "updateCollection": "update_collection",
        "deleteCollection": "delete_collection",
        "fetchCollectionData": "fetch_collection_data",
        "listFields": "list_fields",
        "createField": "create_field",
        "updateField": "update_field",
        "deleteField": "delete_field",
        "listPages": "list_pages",
        "getPage": "get_page",
        "createPage": "create_page",
        "updatePage": "update_page",
        "deletePage": "delete_page",
        "getUiSchema": "get_ui_schema",
        "updateUiSchema": "update_ui_schema",
    }
    out: dict[str, Any] = {}
    for alias, target in aliases.items():
        tool = _TOOL_BY_SNAKE_NAME.get(target)
        if tool is not None:
            out[alias] = tool
    return out


# Expose both snake_case (native) and selected camelCase aliases to maximize compatibility.
TOOL_REGISTRY: dict[str, Any] = dict(_TOOL_BY_SNAKE_NAME)
TOOL_REGISTRY.update(_build_aliases())

# Also expose a camelCase form for every snake tool, but only if it does not collide.
for snake_name, tool in _TOOL_BY_SNAKE_NAME.items():
    TOOL_REGISTRY.setdefault(_snake_to_camel(snake_name), tool)


@dataclass(frozen=True)
class GraphServiceDefinition:
    name: str
    factory: Callable[[str | None], Any]
    operations: tuple[str, ...]
    description: str


def _public_async_methods(cls: type, excluded: set[str] | None = None) -> tuple[str, ...]:
    excluded = excluded or set()
    methods: list[str] = []
    for name, member in inspect.getmembers(cls, predicate=inspect.isfunction):
        if name.startswith("_") or name in excluded:
            continue
        if inspect.iscoroutinefunction(member):
            methods.append(name)
    return tuple(methods)


GRAPH_SERVICE_REGISTRY = {
    "projects": GraphServiceDefinition(
        name="projects",
        factory=ProjectService,
        operations=_public_async_methods(ProjectService, {"request", "get", "post", "put", "delete"}),
        description="Project lifecycle and cascade operations.",
    ),
    "collections": GraphServiceDefinition(
        name="collections",
        factory=CollectionService,
        operations=_public_async_methods(CollectionService, {"request", "get", "post", "put", "delete"}),
        description="Collection metadata and data access operations.",
    ),
    "fields": GraphServiceDefinition(
        name="fields",
        factory=FieldService,
        operations=_public_async_methods(FieldService, {"request", "get", "post", "put", "delete"}),
        description="Field schema lifecycle operations.",
    ),
    "flows": GraphServiceDefinition(
        name="flows",
        factory=FlowService,
        operations=_public_async_methods(FlowService, {"request", "get", "post", "put", "delete"}),
        description="Workflow and workflow-node operations.",
    ),
    "pages": GraphServiceDefinition(
        name="pages",
        factory=PageService,
        operations=_public_async_methods(PageService, {"request", "get", "post", "put", "delete"}),
        description="Desktop route and UI schema operations.",
    ),
    "records": GraphServiceDefinition(
        name="records",
        factory=lambda token: RecordService("system_projects", token),
        operations=_public_async_methods(RecordService, {"request", "get", "post", "put", "delete"}),
        description="Generic record CRUD service; defaults to system_projects collection.",
    ),
}


def list_graph_tools() -> list[dict[str, Any]]:
    tools = []
    for tool_name, tool in TOOL_REGISTRY.items():
        tools.append(
            {
                "name": tool_name,
                "description": getattr(tool, "description", "") or "",
                "args_schema": _tool_schema(tool),
                "source_module": getattr(getattr(tool, "coroutine", None), "__module__", ""),
            }
        )
    return tools


async def invoke_graph_tool(
    tool_name: str,
    arguments: dict[str, Any] | None = None,
    *,
    token: str | None = None,
    project_id: str | None = None,
    thread_id: str = "graph-mcp",
    metadata: dict[str, Any] | None = None,
) -> Any:
    tool = TOOL_REGISTRY.get(tool_name)
    if tool is None:
        raise KeyError(f"Unknown graph tool: {tool_name}")
    payload = arguments or {}
    runtime_config = build_runtime_config(token=token, project_id=project_id, thread_id=thread_id, metadata=metadata)
    result = await tool.ainvoke(payload, config=runtime_config)
    return _json_or_raw(result)


def list_graph_services() -> list[dict[str, Any]]:
    services = []
    for definition in GRAPH_SERVICE_REGISTRY.values():
        services.append(
            {
                "name": definition.name,
                "description": definition.description,
                "operations": list(definition.operations),
            }
        )
    return services


async def invoke_graph_service(
    service_name: str,
    operation: str,
    arguments: dict[str, Any] | None = None,
    *,
    token: str | None = None,
) -> Any:
    definition = GRAPH_SERVICE_REGISTRY.get(service_name)
    if definition is None:
        raise KeyError(f"Unknown graph service: {service_name}")
    if operation not in definition.operations:
        raise KeyError(f"Unsupported operation '{operation}' for graph service '{service_name}'")

    service = definition.factory(token)
    method = getattr(service, operation)
    result = method(**(arguments or {}))
    if inspect.isawaitable(result):
        result = await result
    return _json_or_raw(result)

